import sys
import time
import threading
import random
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from commun.reseau import ServeurReseau, envoyer_message
from commun.affichage import log_evenement, afficher_message, console
from rich.table import Table

class ProcessusSnapshot:
    def __init__(self, mon_id, N):
        self.id = mon_id
        self.N = N
        
        self.etat_local = {"compteur_recus": 0, "compteur_envoyes": 0}
        
        # Variables pour le snapshot
        self.snapshot_en_cours = False
        self.etat_enregistre = None
        self.canaux_entrants = {k: [] for k in range(1, N + 1) if k != self.id}
        self.canaux_ouverts = {k: True for k in range(1, N + 1) if k != self.id}
        self.marqueurs_recus = 0
        
        self.reseau = ServeurReseau(self.id)
        self.en_cours = True
        self.lock = threading.Lock()

    def demarrer(self, est_initiateur=False):
        self.reseau.demarrer()
        log_evenement(f"Processus {self.id} (Snapshot) démarré.", "SUCCES")
        threading.Thread(target=self.boucle_reception, daemon=True).start()
        threading.Thread(target=self.boucle_metier, daemon=True).start()
        
        if est_initiateur:
            threading.Thread(target=self._declencher_snapshot, daemon=True).start()

    def _declencher_snapshot(self):
        time.sleep(3) # Attendre que le système échange quelques messages
        log_evenement(f"Processus {self.id} INITIE LE SNAPSHOT !", "AVERTISSEMENT")
        self._enregistrer_etat_et_diffuser()

    def _enregistrer_etat_et_diffuser(self):
        with self.lock:
            self.snapshot_en_cours = True
            self.etat_enregistre = self.etat_local.copy()
            self.canaux_entrants = {k: [] for k in range(1, self.N + 1) if k != self.id}
            self.canaux_ouverts = {k: True for k in range(1, self.N + 1) if k != self.id}
            self.marqueurs_recus = 0
            
        log_evenement(f"P{self.id} enregistre son état: {self.etat_enregistre}", "INFO")
        
        for j in range(1, self.N + 1):
            if j != self.id:
                threading.Thread(target=envoyer_message, args=(j, {'expediteur': self.id, 'type': 'MARQUEUR'}), daemon=True).start()

    def boucle_metier(self):
        """Boucle qui envoie des messages applicatifs aléatoires."""
        while self.en_cours:
            time.sleep(random.uniform(1.0, 3.0))
            if not self.en_cours:
                break
                
            dest = random.choice([k for k in range(1, self.N + 1) if k != self.id])
            
            with self.lock:
                self.etat_local["compteur_envoyes"] += 1
                valeur = self.etat_local["compteur_envoyes"]
                
            threading.Thread(target=envoyer_message, args=(dest, {'expediteur': self.id, 'type': 'APP', 'valeur': valeur}), daemon=True).start()

    def boucle_reception(self):
        while self.en_cours:
            msg = self.reseau.lire_message(timeout=0.5)
            if msg:
                threading.Thread(target=self.traiter_message, args=(msg,), daemon=True).start()

    def traiter_message(self, msg):
        expediteur = msg['expediteur']
        type_msg = msg['type']
        
        with self.lock:
            if type_msg == 'APP':
                valeur = msg['valeur']
                afficher_message(expediteur, self.id, f"APP({valeur})")
                
                self.etat_local["compteur_recus"] += 1
                
                if self.snapshot_en_cours and self.canaux_ouverts[expediteur]:
                    log_evenement(f"P{self.id} enregistre message en transit sur canal de P{expediteur}: APP({valeur})", "DEBUG")
                    self.canaux_entrants[expediteur].append(msg)
                    
            elif type_msg == 'MARQUEUR':
                afficher_message(expediteur, self.id, "[bold red]MARQUEUR[/bold red]")
                
                if not self.snapshot_en_cours:
                    self._enregistrer_etat_et_diffuser()
                
                self.canaux_ouverts[expediteur] = False
                self.marqueurs_recus += 1
                
                if self.marqueurs_recus == self.N - 1:
                    self.afficher_resultat_snapshot()

    def afficher_resultat_snapshot(self):
        table = Table(title=f"Snapshot partiel reconstitué par P{self.id}", show_header=True)
        table.add_column("État Local", justify="center")
        table.add_column("Canaux (Messages en transit)", justify="left")
        
        etats = f"Envoyés: {self.etat_enregistre['compteur_envoyes']}\nReçus: {self.etat_enregistre['compteur_recus']}"
        
        canaux_str = ""
        for k, msgs in self.canaux_entrants.items():
            if msgs:
                canaux_str += f"Depuis P{k}: {len(msgs)} msg(s) -> {[m['valeur'] for m in msgs]}\n"
            else:
                canaux_str += f"Depuis P{k}: vide\n"
                
        table.add_row(etats, canaux_str.strip())
        console.print(table)
        log_evenement(f"P{self.id} a terminé son snapshot.", "SUCCES")
        self.snapshot_en_cours = False # Reset pour un éventuel futur snapshot

    def arreter(self):
        self.en_cours = False
        self.reseau.arreter()

if __name__ == "__main__":
    if len(sys.argv) < 4:
        print("Usage: python processus.py <mon_id> <N> <est_initiateur>")
        sys.exit(1)
        
    mon_id = int(sys.argv[1])
    N = int(sys.argv[2])
    initiateur = sys.argv[3].lower() == 'true'
    
    p = ProcessusSnapshot(mon_id, N)
    p.demarrer(est_initiateur=initiateur)
    
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        p.arreter()
