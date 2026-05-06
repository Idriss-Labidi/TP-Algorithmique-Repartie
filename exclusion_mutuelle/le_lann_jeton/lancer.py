import subprocess
import sys

N = 5
procs = []

print(f"=== Lancement du scénario Le Lann (Jeton circulant) avec {N} processus ===")
print("Scénario : L'anneau tourne. Le jeton part de P1. P3 est demandeur et l'attrapera.")
print("Appuyez sur Ctrl+C pour arrêter.")
print("-------------------------------------------------------------------------")

try:
    for i in range(1, N + 1):
        scenario = "true" if i == 3 else "false"
        a_jeton = "true" if i == 1 else "false"
        p = subprocess.Popen([sys.executable, "processus.py", str(i), str(N), scenario, a_jeton])
        procs.append(p)

    for p in procs:
        p.wait()
except KeyboardInterrupt:
    print("\nArrêt des processus...")
    for p in procs:
        p.terminate()
    sys.exit(0)
