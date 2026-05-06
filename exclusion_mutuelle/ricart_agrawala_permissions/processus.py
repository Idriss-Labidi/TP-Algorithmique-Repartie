import sys
import time
import threading
import sys
import os

# Ajouter le dossier racine au sys.path pour importer les modules communs
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from commun.reseau import ServeurReseau, envoyer_message
from commun.affichage import log_evenement, afficher_etat_processus, afficher_message

class ProcessusRAP:
    def __init__(self, mon_id, N):
        self.id = mon_id
        self.N = N
        
        self.demande = False
        self.etat = "DEHORS"
        self.H_i = 0
        self.H_max = 0
        self.rep_attendues = 0
        self.differees = {j: False for j in range(1, N + 1)}
        
        self.reseau = ServeurReseau(self.id)
        self.en_cours = True
        self.lock = threading.Lock()

    def demarrer(self):
        self.reseau.demarrer()
        log_evenement(f"Processus {self.id} démarré. (N={self.N})", "SUCCES")
        threading.Thread(target=self.boucle_reception, daemon=True).start()

    def boucle_reception(self):
        while self.en_cours:
            msg = self.reseau.lire_message(timeout=0.5)
            if msg:
                with self.lock:
                    self.traiter_message(msg)

    def traiter_message(self, msg):
        expediteur = msg['expediteur']
        type_msg = msg['type']
        
        if type_msg == 'REQ':
            H_j = msg['horloge']
            self.H_max = max(self.H_max, H_j)
            
            # Afficher la réception
            afficher_message(expediteur, self.id, f"REQ(H={H_j})")
            
            # Priorité : ma demande est prioritaire si (je suis demandeur/dedans) ET (mon_H < H_j OU (mon_H == H_j ET mon_id < son_id))
            # Note: si on est DEDANS, on diffère toujours.
            priorite = False
            if self.etat == "DEDANS":
                priorite = True
            elif self.demande:
                if self.H_i < H_j or (self.H_i == H_j and self.id < expediteur):
                    priorite = True
            
            if priorite:
                self.differees[expediteur] = True
                log_evenement(f"Processus {self.id} diffère la réponse à {expediteur} (Ma prio est supérieure)", "AVERTISSEMENT")
            else:
                log_evenement(f"Processus {self.id} accorde la permission à {expediteur} immédiatement", "INFO")
                # Envoyer REP immédiatement
                # Pour éviter un blocage dans le lock, on peut l'envoyer dans un thread séparé ou rapidement
                threading.Thread(target=envoyer_message, args=(expediteur, {'expediteur': self.id, 'type': 'REP'}), daemon=True).start()
                
        elif type_msg == 'REP':
            afficher_message(expediteur, self.id, "REP")
            self.rep_attendues -= 1

    def demander_sc(self):
        with self.lock:
            self.demande = True
            self.etat = "DEMANDEUR"
            self.H_i = self.H_max + 1
            self.rep_attendues = self.N - 1
            
        afficher_etat_processus(self.id, self.etat, self.H_i, f"Demande SC avec horloge {self.H_i}")
        
        # Diffuser REQ à tous les autres
        for j in range(1, self.N + 1):
            if j != self.id:
                threading.Thread(target=envoyer_message, args=(j, {'expediteur': self.id, 'type': 'REQ', 'horloge': self.H_i}), daemon=True).start()
        
        # Attendre toutes les réponses
        while self.rep_attendues > 0 and self.en_cours:
            time.sleep(0.1)
            
        if not self.en_cours:
            return

        with self.lock:
            self.etat = "DEDANS"
        
        afficher_etat_processus(self.id, self.etat, self.H_i, "Entre en Section Critique !")

    def executer_sc(self):
        # Simulation du temps passé en SC
        log_evenement(f"*** Processus {self.id} exécute la Section Critique ***", "SUCCES")
        time.sleep(2)

    def liberer_sc(self):
        with self.lock:
            self.etat = "DEHORS"
            self.demande = False
            afficher_etat_processus(self.id, self.etat, self.H_i, "Sortie de la Section Critique")
            
            # Envoyer les réponses différées
            for j in range(1, self.N + 1):
                if self.differees[j]:
                    self.differees[j] = False
                    log_evenement(f"Processus {self.id} envoie REP différé à {j}", "INFO")
                    threading.Thread(target=envoyer_message, args=(j, {'expediteur': self.id, 'type': 'REP'}), daemon=True).start()

    def arreter(self):
        self.en_cours = False
        self.reseau.arreter()

if __name__ == "__main__":
    if len(sys.argv) < 4:
        print("Usage: python processus.py <mon_id> <N> <scenario_demandeur>")
        sys.exit(1)
        
    mon_id = int(sys.argv[1])
    N = int(sys.argv[2])
    scenario = sys.argv[3].lower() == 'true'
    
    p = ProcessusRAP(mon_id, N)
    p.demarrer()
    
    try:
        # Attendre un peu que tout le monde démarre
        time.sleep(2)
        
        if scenario:
            # P1 et P3 demandent en même temps
            time.sleep(mon_id * 0.2) # léger décalage
            p.demander_sc()
            p.executer_sc()
            p.liberer_sc()
        
        # Maintenir en vie
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        p.arreter()
