# G:\Romul\scripts\_patch_gguf_pretok.py
"""Перезаписать core_finance.gguf: pre-tokenizer gpt2 → llama-bpe."""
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

# Читаем
reader = gguf.GGUFReader(src)
arch = reader.get_field("general.architecture").contents()
print(f"arch: {arch}")

# Меняем pre-tokenizer
pre_field = reader.get_field("tokenizer.ggml.pre")
old_pre = pre_field.contents() if pre_field else "N/A"
print(f"old pre: {old_pre}")

# Создаём writer
writer = gguf.GGUFWriter(dst, arch)

# Копируем все KV-пары, заменяя pre
for field in reader.fields.values():
    name = field.name
    if name == "tokenizer.ggml.pre":
        # Заменяем на llama-bpe
        writer.add_string(name, "llama-bpe")
        print(f"  {name}: {old_pre} -> llama-bpe")
    elif name == "GGUF.version":
        continue  # writer сам добавит
    else:
        # Копируем как есть
        kind = field.types[0]
        if kind == gguf.GGUFValueType.ARRAY:
            sub = field.types[1]
            arr = field.contents()
            writer.add_array(name, arr)
        elif kind == gguf.GGUFValueType.STRING:
            writer.add_string(name, field.contents())
        elif kind == gguf.GGUFValueType.UINT32:
            writer.add_uint32(name, field.contents())
        elif kind == gguf.GGUFValueType.UINT64:
            writer.add_uint64(name, field.contents())
        elif kind == gguf.GGUFValueType.INT32:
            writer.add_int32(name, field.contents())
        elif kind == gguf.GGUFValueType.INT64:
            writer.add_int64(name, field.contents())
        elif kind == gguf.GGUFValueType.FLOAT32:
            writer.add_float32(name, field.contents())
        elif kind == gguf.GGUFValueType.FLOAT64:
            writer.add_float64(name, field.contents())
        elif kind == gguf.GGUFValueType.BOOL:
            writer.add_bool(name, field.contents())
        else:
            print(f"  skip {name}: type {kind}")

# Копируем тензоры
for tensor in reader.tensors:
    name = tensor.name
    data = np.ascontiguousarray(tensor.data)
    writer.add_tensor(name, data, raw_dtype=tensor.tensor_type)

writer.write_header_to_file()
writer.write_kv_data_to_file()
writer.write_tensors_to_file()
writer.close()

print(f"OK: {dst}")
print(f"size: {os.path.getsize(dst)} bytes")