import sys
import time
import threading
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from commun.reseau import ServeurReseau, envoyer_message
from commun.affichage import log_evenement, afficher_etat_processus, afficher_anneau

class ProcessusLeLannJeton:
    def __init__(self, mon_id, N):
        self.id = mon_id
        self.N = N
        self.suivant = self.id + 1 if self.id < self.N else 1
        
        self.etat = "DEHORS"
        self.possede_jeton = False
        self.horloge = 0 # Optionnel, juste pour l'affichage
        
        self.reseau = ServeurReseau(self.id)
        self.en_cours = True
        self.lock = threading.Lock()

    def demarrer(self, a_jeton=False):
        self.reseau.demarrer()
        log_evenement(f"Processus {self.id} (Le Lann Jeton) démarré. Suivant: {self.suivant}", "SUCCES")
        
        if a_jeton:
            self.possede_jeton = True
            log_evenement(f"Processus {self.id} initialise le jeton.", "INFO")
            
        threading.Thread(target=self.boucle_reception, daemon=True).start()
        
        # Le processus initial envoie le jeton au suivant après un court instant
        if a_jeton:
            threading.Thread(target=self._declencher_jeton, daemon=True).start()

    def _declencher_jeton(self):
        time.sleep(1)
        self._traiter_jeton()

    def boucle_reception(self):
        while self.en_cours:
            msg = self.reseau.lire_message(timeout=0.5)
            if msg:
                if msg['type'] == 'JETON':
                    # afficher_message(msg['expediteur'], self.id, "JETON")
                    self.horloge += 1
                    with self.lock:
                        self.possede_jeton = True
                        
                    # On affiche l'anneau en temps réel
                    afficher_anneau(list(range(1, self.N + 1)), position_jeton=self.id)
                    
                    self._traiter_jeton()

    def _traiter_jeton(self):
        with self.lock:
            if self.etat == "DEMANDEUR":
                self.etat = "DEDANS"
                afficher_etat_processus(self.id, self.etat, self.horloge, "Capture le jeton et entre en SC")
            else:
                self._passer_jeton()

    def _passer_jeton(self):
        self.possede_jeton = False
        # log_evenement(f"Processus {self.id} passe le jeton à {self.suivant}", "DEBUG")
        time.sleep(0.5) # Pour ralentir un peu la circulation visuelle
        threading.Thread(target=envoyer_message, args=(self.suivant, {'expediteur': self.id, 'type': 'JETON'}), daemon=True).start()

    def demander_sc(self):
        with self.lock:
            self.etat = "DEMANDEUR"
        afficher_etat_processus(self.id, self.etat, self.horloge, "Demande SC, attend le jeton...")
        
        while self.en_cours:
            with self.lock:
                if self.etat == "DEDANS":
                    break
            time.sleep(0.1)

    def executer_sc(self):
        log_evenement(f"*** Processus {self.id} exécute la Section Critique ***", "SUCCES")
        time.sleep(3)

    def liberer_sc(self):
        with self.lock:
            self.etat = "DEHORS"
            afficher_etat_processus(self.id, self.etat, self.horloge, "Sort de SC et libère le jeton")
            self._passer_jeton()

    def arreter(self):
        self.en_cours = False
        self.reseau.arreter()

if __name__ == "__main__":
    if len(sys.argv) < 5:
        print("Usage: python processus.py <mon_id> <N> <scenario_demandeur> <a_jeton_initial>")
        sys.exit(1)
        
    mon_id = int(sys.argv[1])
    N = int(sys.argv[2])
    scenario = sys.argv[3].lower() == 'true'
    a_jeton = sys.argv[4].lower() == 'true'
    
    p = ProcessusLeLannJeton(mon_id, N)
    p.demarrer(a_jeton)
    
    try:
        time.sleep(3) # Attendre que le jeton commence à circuler
        
        if scenario:
            time.sleep(mon_id * 0.5)
            p.demander_sc()
            p.executer_sc()
            p.liberer_sc()
            
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        p.arreter()
