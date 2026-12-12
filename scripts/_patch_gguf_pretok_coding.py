# G:\Romul\scripts\_patch_gguf_pretok_coding.py
"""Перезаписать core_coding.gguf: gpt2 → llama-bpe."""
import os, sys
import gguf
import numpy as np

_ROOT = r"G:\Romul"
src = os.path.join(_ROOT, "models", "v4.21", "core_coding.gguf")
dst = os.path.join(_ROOT, "models", "v4.21", "core_coding_llama-bpe.gguf")

if not os.path.exists(src):
    print(f"ERROR: {src} не найден")
    sys.exit(1)

reader = gguf.GGUFReader(src)
arch = reader.get_field("general.architecture").contents()
if isinstance(arch, bytes):
    arch = arch.decode("utf-8")

writer = gguf.GGUFWriter(dst, arch)
SKIP_FIELDS = {"GGUF.version", "GGUF.tensor_count", "GGUF.kv_count", "general.architecture"}

def _add_field(writer, name, field):
    val = field.contents()
    kind = field.types[0]
    if kind == gguf.GGUFValueType.STRING:
        if isinstance(val, bytes): val = val.decode("utf-8")
        writer.add_string(name, val)
    elif kind == gguf.GGUFValueType.ARRAY:
        writer.add_array(name, val)
    elif kind == gguf.GGUFValueType.UINT32:
        writer.add_uint32(name, val)
    elif kind == gguf.GGUFValueType.UINT64:
        writer.add_uint64(name, val)
    elif kind == gguf.GGUFValueType.INT32:
        writer.add_int32(name, val)
    elif kind == gguf.GGUFValueType.INT64:
        writer.add_int64(name, val)
    elif kind == gguf.GGUFValueType.FLOAT32:
        writer.add_float32(name, val)
    elif kind == gguf.GGUFValueType.FLOAT64:
        writer.add_float64(name, val)
    elif kind == gguf.GGUFValueType.BOOL:
        writer.add_bool(name, val)

for name, field in reader.fields.items():
    if name in SKIP_FIELDS:
        continue
    if name == "tokenizer.ggml.pre":
        writer.add_string(name, "llama-bpe")
        print(f"  {name}: gpt2 -> llama-bpe")
    else:
        _add_field(writer, name, field)

for tensor in reader.tensors:
    writer.add_tensor(tensor.name, np.ascontiguousarray(tensor.data),
                      raw_dtype=tensor.tensor_type)

writer.write_header_to_file()
writer.write_kv_data_to_file()
writer.write_tensors_to_file()
writer.close()
print(f"OK: {dst} ({os.path.getsize(dst)} bytes)")