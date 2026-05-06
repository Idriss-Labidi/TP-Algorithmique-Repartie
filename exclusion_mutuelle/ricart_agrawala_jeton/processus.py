import sys
import time
import threading
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from commun.reseau import ServeurReseau, envoyer_message
from commun.affichage import log_evenement, afficher_etat_processus, afficher_message, console
from rich.table import Table

class ProcessusRAJeton:
    def __init__(self, mon_id, N):
        self.id = mon_id
        self.N = N
        
        self.etat = "DEHORS"
        self.possede_jeton = False
        
        # Req[j] = plus grand numéro de séquence d'une requête de j connue de i
        self.Req = {j: 0 for j in range(1, N + 1)}
        
        # Le jeton porte aussi un tableau des dernières satisfactions
        self.jeton = {j: 0 for j in range(1, N + 1)}
        
        self.reseau = ServeurReseau(self.id)
        self.en_cours = True
        self.lock = threading.Lock()

    def demarrer(self, a_jeton=False):
        self.reseau.demarrer()
        log_evenement(f"Processus {self.id} (RA Jeton) démarré.", "SUCCES")
        
        if a_jeton:
            self.possede_jeton = True
            log_evenement(f"Processus {self.id} possède le jeton initialement.", "INFO")
            
        threading.Thread(target=self.boucle_reception, daemon=True).start()

    def afficher_etat_interne(self, titre):
        table = Table(title=f"État P{self.id} - {titre}", show_header=True)
        table.add_column("Processus", justify="center")
        table.add_column("Req", justify="center")
        table.add_column("Jeton", justify="center")
        
        for j in range(1, self.N + 1):
            table.add_row(f"P{j}", str(self.Req[j]), str(self.jeton[j]))
        console.print(table)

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
            seq = msg['seq']
            afficher_message(expediteur, self.id, f"REQ(seq={seq})")
            
            self.Req[expediteur] = max(self.Req[expediteur], seq)
            
            if self.possede_jeton and self.etat == "DEHORS" and self.Req[expediteur] > self.jeton[expediteur]:
                self._envoyer_jeton(expediteur)
                
        elif type_msg == 'JETON':
            afficher_message(expediteur, self.id, "JETON REÇU")
            self.possede_jeton = True
            # Mise à jour locale du tableau jeton
            self.jeton = msg['jeton'].copy()
            # Pour s'assurer que les clés sont des entiers (json convertit les clés en strings)
            self.jeton = {int(k): v for k, v in self.jeton.items()}

    def _envoyer_jeton(self, destinataire):
        self.possede_jeton = False
        log_evenement(f"Processus {self.id} envoie le jeton à P{destinataire}", "AVERTISSEMENT")
        
        # On convertit les clés en strings pour la sérialisation JSON
        jeton_a_envoyer = {str(k): v for k, v in self.jeton.items()}
        threading.Thread(target=envoyer_message, args=(destinataire, {'expediteur': self.id, 'type': 'JETON', 'jeton': jeton_a_envoyer}), daemon=True).start()

    def demander_sc(self):
        with self.lock:
            self.etat = "DEMANDEUR"
            
            if not self.possede_jeton:
                self.Req[self.id] += 1
                seq = self.Req[self.id]
                afficher_etat_processus(self.id, self.etat, seq, "Diffusion REQ (Jeton à la demande)")
                
                # Diffuser
                for j in range(1, self.N + 1):
                    if j != self.id:
                        threading.Thread(target=envoyer_message, args=(j, {'expediteur': self.id, 'type': 'REQ', 'seq': seq}), daemon=True).start()
        
        # Attendre le jeton
        while self.en_cours:
            with self.lock:
                if self.possede_jeton:
                    self.etat = "DEDANS"
                    break
            time.sleep(0.1)
            
        afficher_etat_processus(self.id, self.etat, self.Req[self.id], "Entrée en Section Critique")

    def executer_sc(self):
        log_evenement(f"*** Processus {self.id} exécute la Section Critique ***", "SUCCES")
        time.sleep(2)

    def liberer_sc(self):
        with self.lock:
            self.etat = "DEHORS"
            afficher_etat_processus(self.id, self.etat, self.Req[self.id], "Sortie de SC")
            
            self.jeton[self.id] = self.Req[self.id]
            self.afficher_etat_interne("Après SC")
            
            # Ordre de service: i+1...N, 1...i-1
            ordre = list(range(self.id + 1, self.N + 1)) + list(range(1, self.id))
            
            for j in ordre:
                if self.Req[j] > self.jeton[j]:
                    log_evenement(f"P{j} attend le jeton (Req={self.Req[j]} > Jeton={self.jeton[j]}). Envoi en cours...", "INFO")
                    self._envoyer_jeton(j)
                    break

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
    
    p = ProcessusRAJeton(mon_id, N)
    p.demarrer(a_jeton)
    
    try:
        time.sleep(2)
        
        if scenario:
            time.sleep(mon_id * 0.5)
            p.demander_sc()
            p.executer_sc()
            p.liberer_sc()
            
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        p.arreter()
