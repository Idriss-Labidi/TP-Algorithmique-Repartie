import sys
import time
import threading
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from commun.reseau import ServeurReseau, envoyer_message
from commun.affichage import log_evenement, afficher_etat_processus, afficher_message

class ProcessusLamport:
    def __init__(self, mon_id, N):
        self.id = mon_id
        self.N = N
        
        self.etat = "DEHORS"
        self.horloge = 0
        
        # File d'attente locale: dictionnaire {id_processus: (type_message, estampille)}
        self.file_attente = {j: ('REL', 0) for j in range(1, N + 1)}
        
        self.reseau = ServeurReseau(self.id)
        self.en_cours = True
        self.lock = threading.Lock()

    def demarrer(self):
        self.reseau.demarrer()
        log_evenement(f"Processus {self.id} (Lamport) démarré.", "SUCCES")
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
        H_j = msg['horloge']
        
        # Mise à jour de l'horloge logique
        self.horloge = max(self.horloge, H_j) + 1
        
        if type_msg == 'REQ':
            afficher_message(expediteur, self.id, f"REQ(H={H_j})")
            self.file_attente[expediteur] = ('REQ', H_j)
            
            # Envoi ACQ
            self.horloge += 1
            threading.Thread(target=envoyer_message, args=(expediteur, {'expediteur': self.id, 'type': 'ACQ', 'horloge': self.horloge}), daemon=True).start()
            
        elif type_msg == 'ACQ':
            afficher_message(expediteur, self.id, f"ACQ(H={H_j})")
            if self.file_attente[expediteur][0] != 'REQ':
                self.file_attente[expediteur] = ('ACQ', H_j)
                
        elif type_msg == 'REL':
            afficher_message(expediteur, self.id, f"REL(H={H_j})")
            self.file_attente[expediteur] = ('REL', H_j)

    def verifier_condition_sc(self):
        with self.lock:
            if self.file_attente[self.id][0] != 'REQ':
                return False
                
            mon_h = self.file_attente[self.id][1]
            
            # 1. Ma requête doit être la plus ancienne (estampille min, puis id min)
            for j in range(1, self.N + 1):
                if j != self.id and self.file_attente[j][0] == 'REQ':
                    son_h = self.file_attente[j][1]
                    if son_h < mon_h or (son_h == mon_h and j < self.id):
                        return False
            
            # 2. J'ai reçu un message de tout le monde avec une estampille > à celle de ma requête
            for j in range(1, self.N + 1):
                if j != self.id:
                    if self.file_attente[j][1] <= mon_h:
                        return False
            
            return True

    def demander_sc(self):
        with self.lock:
            self.etat = "DEMANDEUR"
            self.horloge += 1
            self.file_attente[self.id] = ('REQ', self.horloge)
            
        afficher_etat_processus(self.id, self.etat, self.horloge, "Diffusion REQ")
        
        # Diffuser REQ à tous
        with self.lock:
            h_req = self.horloge
        
        for j in range(1, self.N + 1):
            if j != self.id:
                threading.Thread(target=envoyer_message, args=(j, {'expediteur': self.id, 'type': 'REQ', 'horloge': h_req}), daemon=True).start()
        
        # Attendre conditions SC
        while self.en_cours and not self.verifier_condition_sc():
            time.sleep(0.1)
            
        if not self.en_cours:
            return

        with self.lock:
            self.etat = "DEDANS"
        
        afficher_etat_processus(self.id, self.etat, self.horloge, "Conditions réunies -> Entrée en SC")

    def executer_sc(self):
        log_evenement(f"*** Processus {self.id} exécute la Section Critique ***", "SUCCES")
        time.sleep(2)

    def liberer_sc(self):
        with self.lock:
            self.etat = "DEHORS"
            self.horloge += 1
            self.file_attente[self.id] = ('REL', self.horloge)
            h_rel = self.horloge
            
        afficher_etat_processus(self.id, self.etat, self.horloge, "Sortie SC et diffusion REL")
        
        for j in range(1, self.N + 1):
            if j != self.id:
                threading.Thread(target=envoyer_message, args=(j, {'expediteur': self.id, 'type': 'REL', 'horloge': h_rel}), daemon=True).start()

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
    
    p = ProcessusLamport(mon_id, N)
    p.demarrer()
    
    try:
        time.sleep(2)
        
        if scenario:
            time.sleep(mon_id * 0.2)
            p.demander_sc()
            p.executer_sc()
            p.liberer_sc()
            
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        p.arreter()
