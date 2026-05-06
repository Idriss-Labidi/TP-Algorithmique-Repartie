import subprocess
import sys
import time

N = 6
procs = []

print(f"=== Lancement du scénario Bully avec {N} processus ===")
print("Scénario : P6 (le plus grand) est 'en panne' (non lancé).")
print("P1 initie l'élection. O(N^2) messages seront échangés dans le pire cas.")
print("P5 devrait être élu à la fin.")
print("Appuyez sur Ctrl+C pour arrêter.")
print("-------------------------------------------------------------------------")

try:
    # On ne lance que 1 à 5, 6 est en panne
    for i in range(1, 6):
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
