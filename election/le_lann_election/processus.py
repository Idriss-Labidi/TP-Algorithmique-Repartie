import sys
import time
import threading
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from commun.reseau import ServeurReseau, envoyer_message
from commun.affichage import log_evenement, afficher_anneau, afficher_message

class ProcessusLeLannElection:
    def __init__(self, mon_id, N):
        self.id = mon_id
        self.N = N
        self.suivant = self.id + 1 if self.id < self.N else 1
        
        self.min_id = self.id
        self.statut = "INCONNU"
        self.messages_recus = 0
        
        self.reseau = ServeurReseau(self.id)
        self.en_cours = True
        self.lock = threading.Lock()

    def demarrer(self, est_initiateur=False):
        self.reseau.demarrer()
        log_evenement(f"Processus {self.id} (Le Lann Election) démarré. Suivant: {self.suivant}", "SUCCES")
        threading.Thread(target=self.boucle_reception, daemon=True).start()
        
        if est_initiateur:
            threading.Thread(target=self._declencher_election, daemon=True).start()

    def _declencher_election(self):
        time.sleep(2)
        log_evenement(f"Processus {self.id} initie une élection en envoyant son ID", "INFO")
        threading.Thread(target=envoyer_message, args=(self.suivant, {'expediteur': self.id, 'type': 'ELECTION', 'candidat': self.id}), daemon=True).start()

    def boucle_reception(self):
        while self.en_cours:
            msg = self.reseau.lire_message(timeout=0.5)
            if msg:
                with self.lock:
                    self.traiter_message(msg)

    def traiter_message(self, msg):
        expediteur = msg['expediteur']
        type_msg = msg['type']
        
        if type_msg == 'ELECTION':
            id_courant = msg['candidat']
            afficher_message(expediteur, self.id, f"ELECTION({id_courant})")
            
            self.messages_recus += 1
            
            if id_courant < self.min_id:
                self.min_id = id_courant
                log_evenement(f"P{self.id} met à jour son minimum: {self.min_id}", "DEBUG")
                
            if id_courant != self.id:
                log_evenement(f"P{self.id} relaie le candidat {id_courant}", "DEBUG")
                threading.Thread(target=envoyer_message, args=(self.suivant, {'expediteur': self.id, 'type': 'ELECTION', 'candidat': id_courant}), daemon=True).start()
            else:
                # J'ai reçu mon propre ID ! Fin du tour pour moi
                log_evenement(f"P{self.id} a reçu son propre ID (tour complet).", "INFO")
                if self.min_id == self.id:
                    self.statut = "ÉLU"
                    log_evenement(f"Je suis le minimum ({self.min_id}) ! JE SUIS L'ÉLU 👑", "SUCCES")
                    afficher_anneau(list(range(1, self.N + 1)), elu=self.id)
                else:
                    self.statut = "NON-ÉLU"
                    log_evenement(f"Je ne suis pas le minimum ({self.min_id} < {self.id}). Je suis NON-ÉLU.", "AVERTISSEMENT")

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
    
    p = ProcessusLeLannElection(mon_id, N)
    p.demarrer(est_initiateur=initiateur)
    
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        p.arreter()
