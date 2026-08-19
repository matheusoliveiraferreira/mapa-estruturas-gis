import re

# Lê o arquivo original
with open('app.py', 'r', encoding='utf-8', errors='ignore') as f:
    lines = f.readlines()

# Corrige a indentação na linha problemática (1367)
if len(lines) >= 1367:
    # Verifica se a linha contém "except Exception as e:"
    if "except Exception as e:" in lines[1366]:
        # Ajusta a indentação para corresponder ao bloco try
        indent = re.match(r'^(\s*)', lines[1366-10]).group(1)  # Pega a indentação de uma linha anterior no mesmo bloco
        lines[1366] = indent + "except Exception as e:\n"
        print(f"Indentação corrigida na linha 1367")

# Salva o arquivo corrigido
with open('app_fixed.py', 'w', encoding='utf-8') as f:
    f.writelines(lines)

print("Arquivo corrigido salvo como app_fixed.py")
