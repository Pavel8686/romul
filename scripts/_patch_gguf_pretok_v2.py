# G:\Romul\scripts\_patch_gguf_pretok_v2.py
"""Перезаписать core_finance.gguf: gpt2 → llama-bpe (без дублей служебных полей)."""
import os, sys
import gguf
import numpy as np

_ROOT = r"G:\Romul"
src = os.path.join(_ROOT, "models", "v4.21", "core_finance.gguf")
dst = os.path.join(_ROOT, "models", "v4.21", "core_finance_llama-bpe.gguf")

if not os.path.exists(src):
    print(f"ERROR: {src} не найден")
    sys.exit(1)

print(f"src: {src}")
print(f"dst: {dst}")

reader = gguf.GGUFReader(src)

# Architecture
arch = reader.get_field("general.architecture").contents()
if isinstance(arch, bytes):
    arch = arch.decode("utf-8")
print(f"arch: {arch}")

# Создаём writer с архитектурой (writer сам добавит general.architecture)
writer = gguf.GGUFWriter(dst, arch)

# Список служебных полей, которые writer добавит сам
SKIP_FIELDS = {
    "GGUF.version", "GGUF.tensor_count", "GGUF.kv_count",
    "general.architecture",
}

def _add_field(writer, name, field):
    """Скопировать одно KV-поле (по типу)."""
    try:
        val = field.contents()
    except Exception as e:
        print(f"  skip {name}: contents error {e}")
        return

    kind = field.types[0]
    try:
        if kind == gguf.GGUFValueType.STRING:
            if isinstance(val, bytes):
                val = val.decode("utf-8")
            writer.add_string(name, val)
        elif kind == gguf.GGUFValueType.ARRAY:
            writer.add_array(name, val)
        elif kind == gguf.GGUFValueType.UINT8:
            writer.add_uint8(name, val)
        elif kind == gguf.GGUFValueType.UINT16:
            writer.add_uint16(name, val)
        elif kind == gguf.GGUFValueType.UINT32:
            writer.add_uint32(name, val)
        elif kind == gguf.GGUFValueType.UINT64:
            writer.add_uint64(name, val)
        elif kind == gguf.GGUFValueType.INT8:
            writer.add_int8(name, val)
        elif kind == gguf.GGUFValueType.INT16:
            writer.add_int16(name, val)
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
        else:
            print(f"  skip {name}: type {kind}")
    except Exception as e:
        print(f"  skip {name}: add error {e}")

# Копируем KV-поля
for name, field in reader.fields.items():
    if name in SKIP_FIELDS:
        continue
    if name == "tokenizer.ggml.pre":
        writer.add_string(name, "llama-bpe")
        print(f"  {name}: gpt2 -> llama-bpe")
    else:
        _add_field(writer, name, field)

# Копируем тензоры
print(f"  tensors: {len(reader.tensors)}")
for tensor in reader.tensors:
    name = tensor.name
    data = np.ascontiguousarray(tensor.data)
    writer.add_tensor(name, data, raw_dtype=tensor.tensor_type)

# Записываем
writer.write_header_to_file()
writer.write_kv_data_to_file()
writer.write_tensors_to_file()
writer.close()

print(f"OK: {dst}")
print(f"size: {os.path.getsize(dst)} bytes")