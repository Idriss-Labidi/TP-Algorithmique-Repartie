import subprocess
import sys
import time

N = 4
procs = []

print(f"=== Lancement du scénario Snapshot Chandy-Lamport avec {N} processus ===")
print("Scénario : Les processus s'envoient des messages aléatoires en continu.")
print("Après 3 secondes, P1 initiera un snapshot global.")
print("Observez les messages capturés en transit dans les canaux !")
print("Appuyez sur Ctrl+C pour arrêter.")
print("-------------------------------------------------------------------------")

try:
    for i in range(1, N + 1):
        initiateur = "true" if i == 1 else "false"
        p = subprocess.Popen([sys.executable, "processus.py", str(i), str(N), initiateur])
        procs.append(p)

    for p in procs:
        p.wait()
except KeyboardInterrupt:
    print("\nArrêt des processus...")
    for p in procs:
        p.terminate()
    sys.exit(0)
