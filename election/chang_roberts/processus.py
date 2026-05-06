import sys
import time
import threading
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from commun.reseau import ServeurReseau, envoyer_message
from commun.affichage import log_evenement, afficher_anneau, afficher_message

class ProcessusChangRoberts:
    def __init__(self, mon_id, N):
        self.id = mon_id
        self.N = N
        self.suivant = self.id + 1 if self.id < self.N else 1
        
        self.participant = False
        self.coordinateur = None
        
        self.reseau = ServeurReseau(self.id)
        self.en_cours = True
        self.lock = threading.Lock()

    def demarrer(self, est_initiateur=False):
        self.reseau.demarrer()
        log_evenement(f"Processus {self.id} (Chang-Roberts) démarré. Suivant: {self.suivant}", "SUCCES")
        threading.Thread(target=self.boucle_reception, daemon=True).start()
        
        if est_initiateur:
            threading.Thread(target=self._declencher_election, daemon=True).start()

    def _declencher_election(self):
        time.sleep(2)  # Attendre que tout le monde soit prêt
        with self.lock:
            self.participant = True
            
        log_evenement(f"Processus {self.id} initie une élection !", "INFO")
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
            candidat = msg['candidat']
            afficher_message(expediteur, self.id, f"ELECTION(c={candidat})")
            
            if candidat > self.id:
                log_evenement(f"P{self.id} relaie candidat {candidat} > {self.id}", "DEBUG")
                self.participant = True
                threading.Thread(target=envoyer_message, args=(self.suivant, {'expediteur': self.id, 'type': 'ELECTION', 'candidat': candidat}), daemon=True).start()
                
            elif candidat < self.id and not self.participant:
                log_evenement(f"P{self.id} se substitue à {candidat} (je suis > et non-participant)", "DEBUG")
                self.participant = True
                threading.Thread(target=envoyer_message, args=(self.suivant, {'expediteur': self.id, 'type': 'ELECTION', 'candidat': self.id}), daemon=True).start()
                
            elif candidat == self.id:
                log_evenement(f"P{self.id} est l'ÉLU ! Son message a fait le tour.", "SUCCES")
                self.coordinateur = self.id
                self.participant = False
                # Diffuser l'élu
                threading.Thread(target=envoyer_message, args=(self.suivant, {'expediteur': self.id, 'type': 'ELU', 'coordinateur': self.id}), daemon=True).start()
            
            else:
                log_evenement(f"P{self.id} ignore le candidat {candidat} (déjà participant ou plus petit)", "AVERTISSEMENT")
                
        elif type_msg == 'ELU':
            coordinateur = msg['coordinateur']
            afficher_message(expediteur, self.id, f"ELU(c={coordinateur})")
            
            self.participant = False
            self.coordinateur = coordinateur
            log_evenement(f"P{self.id} reconnait P{coordinateur} comme coordinateur.", "INFO")
            
            if coordinateur != self.id:
                threading.Thread(target=envoyer_message, args=(self.suivant, {'expediteur': self.id, 'type': 'ELU', 'coordinateur': coordinateur}), daemon=True).start()
            else:
                log_evenement("L'annonce a fait le tour, l'élection est terminée.", "SUCCES")
                afficher_anneau(list(range(1, self.N + 1)), elu=self.coordinateur)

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
    
    p = ProcessusChangRoberts(mon_id, N)
    p.demarrer(est_initiateur=initiateur)
    
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        p.arreter()
