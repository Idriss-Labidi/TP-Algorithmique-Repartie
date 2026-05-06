import sys
import time
import threading
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from commun.reseau import ServeurReseau, envoyer_message
from commun.affichage import log_evenement, afficher_message

class ProcessusBully:
    def __init__(self, mon_id, N):
        self.id = mon_id
        self.N = N
        
        self.coordinateur = None
        self.en_election = False
        self.reponse_recue = False
        
        self.reseau = ServeurReseau(self.id)
        self.en_cours = True
        self.lock = threading.Lock()

    def demarrer(self, est_initiateur=False):
        self.reseau.demarrer()
        log_evenement(f"Processus {self.id} (Bully) démarré.", "SUCCES")
        threading.Thread(target=self.boucle_reception, daemon=True).start()
        
        if est_initiateur:
            threading.Thread(target=self.demarrer_election, daemon=True).start()

    def demarrer_election(self):
        with self.lock:
            if self.en_election:
                return
            self.en_election = True
            self.reponse_recue = False
            
        log_evenement(f"Processus {self.id} démarre une élection !", "INFO")
        cibles = range(self.id + 1, self.N + 1)
        
        if not cibles:
            # Je suis le plus grand, je m'élis immédiatement
            self.declarer_victoire()
            return
            
        # Diffuser ELECTION aux plus grands
        for j in cibles:
            threading.Thread(target=envoyer_message, args=(j, {'expediteur': self.id, 'type': 'ELECTION'}), daemon=True).start()
            
        # Attendre les réponses (timeout de 2 secondes)
        time.sleep(2)
        
        with self.lock:
            if not self.reponse_recue and self.en_election:
                # Aucune réponse d'un processus plus grand -> je gagne
                self.declarer_victoire()

    def declarer_victoire(self):
        self.coordinateur = self.id
        self.en_election = False
        log_evenement(f"P{self.id} s'élit LUI-MÊME coordinateur 👑 !", "SUCCES")
        
        # Diffuser ELU à tout le monde
        for j in range(1, self.N + 1):
            if j != self.id:
                threading.Thread(target=envoyer_message, args=(j, {'expediteur': self.id, 'type': 'ELU', 'coordinateur': self.id}), daemon=True).start()

    def boucle_reception(self):
        while self.en_cours:
            msg = self.reseau.lire_message(timeout=0.5)
            if msg:
                threading.Thread(target=self.traiter_message, args=(msg,), daemon=True).start()

    def traiter_message(self, msg):
        expediteur = msg['expediteur']
        type_msg = msg['type']
        
        if type_msg == 'ELECTION':
            afficher_message(expediteur, self.id, "ELECTION")
            # Répondre OK
            threading.Thread(target=envoyer_message, args=(expediteur, {'expediteur': self.id, 'type': 'OK'}), daemon=True).start()
            
            # Et je démarre moi-même une élection si ce n'est pas déjà fait
            self.demarrer_election()
            
        elif type_msg == 'OK':
            afficher_message(expediteur, self.id, "OK")
            with self.lock:
                self.reponse_recue = True
                
        elif type_msg == 'ELU':
            coordinateur = msg['coordinateur']
            afficher_message(expediteur, self.id, f"ELU(c={coordinateur})")
            with self.lock:
                self.coordinateur = coordinateur
                self.en_election = False
            log_evenement(f"P{self.id} reconnait P{coordinateur} comme coordinateur.", "INFO")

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
    
    p = ProcessusBully(mon_id, N)
    p.demarrer(est_initiateur=initiateur)
    
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        p.arreter()
