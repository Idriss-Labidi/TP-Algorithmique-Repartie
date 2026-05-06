import socket
import json
import threading
import queue

def obtenir_port(processus_id):
    """Retourne le port associé à un ID de processus (ex: 1 -> 5001)."""
    return 5000 + processus_id

class ServeurReseau:
    def __init__(self, processus_id):
        self.processus_id = processus_id
        self.port = obtenir_port(processus_id)
        self.file_messages = queue.Queue()
        self.serveur_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.serveur_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.serveur_socket.bind(("127.0.0.1", self.port))
        self.en_cours = True
        self.thread_serveur = threading.Thread(target=self._ecouter, daemon=True)

    def demarrer(self):
        self.serveur_socket.listen(10)
        self.thread_serveur.start()

    def _ecouter(self):
        while self.en_cours:
            try:
                self.serveur_socket.settimeout(1.0)
                conn, addr = self.serveur_socket.accept()
                threading.Thread(target=self._traiter_client, args=(conn,), daemon=True).start()
            except socket.timeout:
                continue
            except Exception as e:
                if self.en_cours:
                    print(f"[Réseau] Erreur d'écoute P{self.processus_id} : {e}")

    def _traiter_client(self, conn):
        try:
            data = conn.recv(4096).decode('utf-8')
            if data:
                message = json.loads(data)
                self.file_messages.put(message)
        except Exception as e:
            pass
        finally:
            conn.close()

    def arreter(self):
        self.en_cours = False
        self.serveur_socket.close()
        self.thread_serveur.join()

    def lire_message(self, timeout=None):
        """Retourne le prochain message reçu, ou None si timeout."""
        try:
            return self.file_messages.get(timeout=timeout)
        except queue.Empty:
            return None

def envoyer_message(dest_id, message_dict):
    """Envoie un message (dictionnaire) via TCP au processus de destination."""
    port_dest = obtenir_port(dest_id)
    try:
        client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        client_socket.settimeout(2.0)
        client_socket.connect(("127.0.0.1", port_dest))
        data = json.dumps(message_dict).encode('utf-8')
        client_socket.sendall(data)
        client_socket.close()
        return True
    except Exception as e:
        return False
