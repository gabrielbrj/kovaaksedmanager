"""
Roda no terminal para testar o login diretamente e ver a resposta da API.
Uso: python debug_login.py
"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from core.api import KovaaksAPI, _fetch_firebase_api_key

print("=== KovaaKs Login Debug ===\n")

print("Buscando Firebase API key do site...")
key = _fetch_firebase_api_key()
print(f"Key encontrada: {key}\n" if key else "Key não encontrada, usando fallback.\n")

email = input("Email: ").strip()
password = input("Senha: ").strip()

api = KovaaksAPI()
try:
    result = api.login(email, password)
    print("\n✓ Login OK!")
    print(json.dumps(result, indent=2, ensure_ascii=False)[:800])
except Exception as e:
    print(f"\n✗ Erro: {e}")
    import traceback; traceback.print_exc()
