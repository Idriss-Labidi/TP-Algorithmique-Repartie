import subprocess
import sys

N = 4
procs = []

print(f"=== Lancement du scénario Lamport avec {N} processus ===")
print("Scénario : P1 et P3 demanderont la section critique simultanément.")
print("P1 ayant un ID plus petit devrait l'obtenir en premier s'ils ont la même estampille.")
print("Appuyez sur Ctrl+C pour arrêter.")
print("-------------------------------------------------------------------------")

try:
    for i in range(1, N + 1):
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
