import subprocess
import sys
import time

N = 4
procs = []

print(f"=== Lancement du scénario Ricart-Agrawala (Permissions) avec {N} processus ===")
print("Scénario : P1 et P3 demanderont la section critique presque simultanément.")
print("Appuyez sur Ctrl+C pour arrêter.")
print("-------------------------------------------------------------------------")

try:
    for i in range(1, N + 1):
        # P1 et P3 vont déclencher une demande
        scenario = "true" if i in [1, 3] else "false"
        p = subprocess.Popen([sys.executable, "processus.py", str(i), str(N), scenario])
        procs.append(p)

    for p in procs:
        p.wait()
except KeyboardInterrupt:
    print("\nArrêt des processus...")
    for p in procs:
        p.terminate()
    sys.exit(0)
