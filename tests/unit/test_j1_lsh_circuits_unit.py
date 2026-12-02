"""Unit tests of su2plaq.j1.lsh_circuits (steps 14.4-14.7, prompts/502): transcoder site steps (classical simulation on the 14 site
codes), wrap_spinnet qubit mapping on a hand-made circuit, native electric layer.  Small, deterministic."""
import numpy as np
import pytest
from qiskit import QuantumCircuit, QuantumRegister

from su2plaq.j1 import lsh, lsh_circuits as C


def _classical(ops, bits, g=0):
    """Run x / cx / ccx / rccx on a bit list (index G = ancilla), ignoring the phases of rccx."""
    st = dict(enumerate(bits))
    st[C.G] = g
    for name, *w in ops:
        if name == "x":
            st[w[0]] ^= 1
        elif name == "cx":
            st[w[1]] ^= st[w[0]]
        else:
            st[w[2]] ^= st[w[0]] & st[w[1]]
    return [st[i] for i in range(len(bits))], st[C.G]


def _site_state(l, c=0):
    bits = [0] * 24
    for k, x in enumerate(l):
        bits[3 * c + k], bits[12 + 3 * c + k] = int(x >= 1), int(x == 2)
    return bits


def _val(bits, c, k):
    return bits[3 * c + k] + bits[12 + 3 * c + k]


@pytest.mark.parametrize("c", [0, 3])
def test_site_steps_on_all_14_site_codes(c):
    """Per site, step 1 gives Z = N_p, step 2 gives X = N_n, step 3 gives Y = floor(J) = floor(N_v / 2); the ancilla returns to 0
    and the other sites are untouched."""
    assert len(lsh.VALID_SITES) == 14
    for l in lsh.VALID_SITES:
        Np, Nn, Nv = lsh.site_flux(l)
        out, g = _classical(C.site_ops(c, 1), _site_state(l, c))
        assert (_val(out, c, 0), _val(out, c, 1), _val(out, c, 2)) == (l[0], l[1], Np) and g == 0
        out, g = _classical(C.site_ops(c, 2), _site_state(l, c))
        assert (_val(out, c, 0), _val(out, c, 1), _val(out, c, 2)) == (Nn, l[1], Np) and g == 0
        out, g = _classical(C.site_ops(c, 3), _site_state(l, c))
        assert (_val(out, c, 0), _val(out, c, 1), _val(out, c, 2)) == (Nn, Nv // 2, Np) and g == 0
        assert all(out[i] == 0 for i in range(24) if i not in (3 * c, 3 * c + 1, 3 * c + 2, 12 + 3 * c, 12 + 3 * c + 1, 12 + 3 * c + 2))


def test_site_map_is_injective_on_valid_sites():
    seen = set()
    for l in lsh.VALID_SITES:
        out, _ = _classical(C.site_ops(0), _site_state(l))
        seen.add(tuple(out))
    assert len(seen) == 14


def test_transcoder_classical_on_inner_codes():
    """The full gate list maps every inner code to the spin-network bits on SN_WIRE and clears the spare wires (classical
    simulation; the exhaustive amplitude check is acceptance M14-T1)."""
    enc = lsh.LSHJ1()
    from su2plaq.j1.spinnet import SpinNetJ1
    sn_codes = SpinNetJ1().inner_codes()
    for code, sc in zip(enc.inner_codes()[::7], sn_codes[::7]):
        bits = [(int(code) >> i) & 1 for i in range(24)]
        out, g = _classical(C.transcoder_ops(), bits)
        want = [0] * 24
        for s, w in enumerate(C.SN_WIRE):
            want[w] = (int(sc) >> s) & 1
        assert out == want and g == 0
    assert len(C.SN_WIRE) == len(set(C.SN_WIRE)) == 16 and not set(C.SN_WIRE) & set(C.SPARE_WIRES)


def test_wrap_spinnet_qubit_mapping_hand_made():
    """A hand-made spin-network circuit (gates on d[0], d[5], d[15] and ancilla qubits 0 and 2 of "a") lands on SN_WIRE and the
    ancilla register between the two transcoders; the core's gate list is reproduced in order."""
    d, a = QuantumRegister(16, "d"), QuantumRegister(3, "a")
    core = QuantumCircuit(d, a)
    core.h(d[0])
    core.cx(d[5], a[0])
    core.ccx(d[15], a[0], a[2])
    core.rz(0.25, d[5])
    w = C.wrap_spinnet(core)
    assert [r.name for r in w.qregs] == ["d", "a"] and w.qregs[0].size == 24 and w.num_qubits == 27
    n_t = len(C.transcoder().data)
    assert len(w.data) == 2 * n_t + 4
    mid = w.data[n_t:n_t + 4]
    idx = lambda inst: [w.find_bit(q).index for q in inst.qubits]
    sw = C.SN_WIRE
    assert [i.operation.name for i in mid] == ["h", "cx", "ccx", "rz"]
    assert idx(mid[0]) == [sw[0]] and idx(mid[1]) == [sw[5], 24] and idx(mid[2]) == [sw[15], 24, 26] and idx(mid[3]) == [sw[5]]
    assert mid[3].operation.params[0] == 0.25
    # the transcoder ancilla is shared with ancilla 0 of the core; empty core: only the two transcoders
    e = C.wrap_spinnet(QuantumCircuit(QuantumRegister(16, "d")))
    assert e.num_qubits == 25 and len(e.data) == 2 * n_t
    # with outer register: d, o, a
    wo = C.wrap_spinnet(core, with_outer=True)
    assert [r.name for r in wo.qregs] == ["d", "o", "a"] and wo.qregs[2].size == 3
    with pytest.raises(ValueError):
        C.wrap_spinnet(QuantumCircuit(QuantumRegister(16, "d"), QuantumRegister(16, "o")))
    with pytest.raises(ValueError):
        C.wrap_spinnet(QuantumCircuit(QuantumRegister(8, "d")))


def test_build_UE_structure_and_errors():
    qc = C.build_UE(0.3)
    names = [i.operation.name for i in qc.data]
    assert names.count("p") == 16 and names.count("cp") == 4 and qc.num_qubits == 24
    qo = C.build_UE(0.3, with_outer=True, include_outer_electric=True)
    assert qo.num_qubits == 48 and len(qo.data) == 5 * 12
    with pytest.raises(ValueError):
        C.build_UE(0.3, include_outer_electric=True)


def test_with_outer_register_is_idle():
    for qc in (C.transcoder(with_outer=True), C.build_class((0, 0, 0, 0), 0.4, with_outer=True)):
        touched = {qc.find_bit(q).index for inst in qc.data for q in inst.qubits}
        assert not touched & set(range(24, 48))
