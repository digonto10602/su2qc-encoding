import hashlib, json, pathlib, copy
from qiskit import QuantumCircuit, QuantumRegister
from qiskit.circuit import Instruction
from su2plaq.j1.compress.seeds import GENERAL_PROGRAM
from su2plaq.j1.wrap import builder as WB, core as WC, evaluate as WE, spec as WS

OUT = pathlib.Path("scratch/tester467"); core = OUT / "core.py"; core.write_text(GENERAL_PROGRAM)
sha = hashlib.sha256(core.read_bytes()).hexdigest()
sp = WS.default_spec("lsh_j1", "class", 0, core_sha256=sha)
[kc] = WC.core_circuits(core.read_bytes(), [sp])
print("core qubits", kc.num_qubits, "gates", len(kc.data), "cx", kc.count_ops().get("cx"))
WB.set_core(sp, kc)
res = {}
def cnt(qc): return WE.count_core_calls(qc, kc)
# 1 twice
b = WB.Builder(sp); b.core(list(range(16))); b.core(list(range(16)))
res["core_twice_same_wires"] = (cnt(b.circuit()), b.core_calls)
b = WB.Builder(sp); b.core(list(range(16))); b.x(0); b.core(list(range(8, 24)))
res["core_twice_x_between_shifted_wires"] = (cnt(b.circuit()), b.core_calls)
# 2 angle changed: take the built circuit, change the first rotation param
b = WB.Builder(sp); b.core(list(range(16)))
qc = b.circuit()
rot = [i for i, ins in enumerate(qc.data) if ins.operation.params and ins.operation.name in ("rz","rx","ry","p","rzz","crz","cp")]
print("rot ops", len(rot), qc.data[rot[0]].operation.name if rot else None)
res["n_rot_in_core"] = len(rot)
for label, idx in (("first", rot[0]), ("last", rot[-1])):
    q2 = qc.copy()
    ins = q2.data[idx]
    op = ins.operation.copy(); op.params = [float(op.params[0]) + 1e-9] + list(op.params[1:])
    q2.data[idx] = ins.replace(operation=op)
    res[f"angle_changed_1e-9_{label}"] = cnt(q2)
    q2 = qc.copy(); ins = q2.data[idx]; op = ins.operation.copy(); op.params = [float(op.params[0]) + 0.1] + list(op.params[1:]); q2.data[idx] = ins.replace(operation=op)
    res[f"angle_changed_0.1_{label}"] = cnt(q2)
# core + one angle-changed copy: count should be 1
b = WB.Builder(sp); b.core(list(range(16)))
q3 = b.circuit(); 
b2 = WB.Builder(sp); b2.core(list(range(16))); qa = b2.circuit()
ins = qa.data[rot[0]]; op = ins.operation.copy(); op.params = [float(op.params[0]) + 0.1] + list(op.params[1:]); qa.data[rot[0]] = ins.replace(operation=op)
cc = q3.copy(); 
for ins in qa.data: cc.append(ins.operation, [cc.qubits[qa.find_bit(q).index] for q in ins.qubits])
res["core_plus_angle_changed_copy"] = cnt(cc)
# 3 permuted data wires (consistent map, valid by rule): any permutation of the 16 data wires
import random
rng = random.Random(467)
perm = list(range(24)); rng.shuffle(perm); w = perm[:16]
b = WB.Builder(sp); b.core(w)
res["core_on_permuted_data_wires"] = (cnt(b.circuit()), b.core_calls, w)
# core data on 16 of 24 wires but one data wire maps from an ancilla position? -> ancilla of core on data wire: build manually
q = QuantumCircuit(QuantumRegister(24, "d"), QuantumRegister(kc.num_qubits - 16 + 2, "anc"))
# map core data -> 0..15, core ancillas -> data wires 16.. (invalid by rule)
mp = list(range(16)) + list(range(16, 16 + kc.num_qubits - 16))
q.append(kc.to_instruction(), mp)
res["core_ancillas_on_data_wires"] = cnt(q.decompose())
# non-injective: two core data qubits on same wire cannot be built by appending; emulate by editing the first cx
q4 = WB.Builder(sp); q4.core(list(range(16))); qq = q4.circuit()
for i, ins in enumerate(qq.data):
    if ins.operation.name == "cx":
        a, bq = [qq.find_bit(x).index for x in ins.qubits]
        qq.data[i] = ins.replace(qubits=[qq.qubits[a], qq.qubits[(a+1)%16 if (a+1)%16 != a else 5]])
        break
res["one_cx_rewired"] = cnt(qq)
# core with a gate inserted inside
b = WB.Builder(sp); b.core(list(range(16))); qq = b.circuit()
mid = len(qq.data)//2
qn = QuantumCircuit(*qq.qregs)
for i, ins in enumerate(qq.data):
    if i == mid: qn.x(20)
    qn.append(ins.operation, [qn.qubits[qq.find_bit(x).index] for x in ins.qubits])
res["x_inserted_midway"] = cnt(qn)
# empty / native
res["empty"] = cnt(QuantumCircuit(QuantumRegister(24, "d")))
print(json.dumps(res, indent=1, default=str))
json.dump(res, open("results/tester/467/probes_count_class0.json", "w"), indent=1, default=str)
