#!/usr/bin/env python3
import os
import sys
import subprocess
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ENV_PATH = PROJECT_ROOT / ".env"

def load_env(path):
    env = {}
    if not path.exists():
        print(f"[erro] .env nao encontrado em {path}")
        sys.exit(1)
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" not in line:
                continue
            key, _, value = line.partition("=")
            env[key.strip()] = value.strip().strip('"').strip("'")
    return env

def start_backend(env):
    host = env.get("BACKEND_HOST", "127.0.0.1")
    port = env.get("BACKEND_PORT")
    if not port:
        print("[erro] BACKEND_PORT nao definida no .env")
        return
    cmd = [
        "php", "-S", f"{host}:{port}",
        "-t", "src/public",
        "src/public/boot.php"
    ]
    print(f"[info] Iniciando backend em http://{host}:{port}")
    print(f"[info] cwd = {PROJECT_ROOT}")
    try:
        subprocess.run(cmd, cwd=PROJECT_ROOT, check=False)
    except FileNotFoundError:
        print("[erro] 'php' nao encontrado no PATH")
    except KeyboardInterrupt:
        print("\n[info] Backend encerrado.")

def menu(env):
    while True:
        print()
        print("=== cata-junto | gerenciador ===")
        print("0 - Sair")
        print("1 - Iniciar servidor backend")
        escolha = input("> ").strip()
        if escolha == "0":
            print("Ate mais.")
            return
        elif escolha == "1":
            start_backend(env)
        else:
            print("[aviso] Opcao invalida.")

def main():
    env = load_env(ENV_PATH)
    menu(env)

if __name__ == "__main__":
    main()
