import subprocess
import sys

N = 5
procs = []

print(f"=== Lancement du scénario Le Lann Élection avec {N} processus ===")
print("Scénario : Tous les processus démarrent en tant qu'initiateurs de l'élection.")
print("Chaque processus fera circuler son ID. P1, ayant le plus petit ID, sera élu.")
print("Appuyez sur Ctrl+C pour arrêter.")
print("-------------------------------------------------------------------------")

try:
    for i in range(1, N + 1):
        initiateur = "true"
        p = subprocess.Popen([sys.executable, "processus.py", str(i), str(N), initiateur])
        procs.append(p)

    for p in procs:
        p.wait()
except KeyboardInterrupt:
    print("\nArrêt des processus...")
    for p in procs:
        p.terminate()
    sys.exit(0)
