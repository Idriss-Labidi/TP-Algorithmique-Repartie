import subprocess
import sys

N = 5
procs = []

print(f"=== Lancement du scénario Ricart-Agrawala (Jeton à la demande) avec {N} processus ===")
print("Scénario : P1 a le jeton. P3 et P5 demandent. P1 libère et l'algorithme choisit l'ordre de service.")
print("Appuyez sur Ctrl+C pour arrêter.")
print("-------------------------------------------------------------------------")

try:
    for i in range(1, N + 1):
        scenario = "true" if i in [3, 5] else "false"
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
