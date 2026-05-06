import time
from rich.console import Console
from rich.table import Table
from rich.text import Text
from rich.panel import Panel

console = Console()

def get_timestamp():
    """Retourne l'heure courante sous forme de chaîne [HH:MM:SS.mmm]."""
    now = time.time()
    ms = int((now - int(now)) * 1000)
    return f"[{time.strftime('%H:%M:%S', time.localtime(now))}.{ms:03d}]"

def log_evenement(message, niveau="INFO"):
    """
    Affiche un log horodaté avec des couleurs en fonction du niveau.
    Niveaux: INFO (blanc/bleu), AVERTISSEMENT (jaune), ERREUR (rouge), SUCCES (vert), DEBUG (gris).
    """
    ts = get_timestamp()
    
    if niveau == "INFO":
        color = "cyan"
    elif niveau == "AVERTISSEMENT":
        color = "yellow"
    elif niveau == "ERREUR":
        color = "red bold"
    elif niveau == "SUCCES":
        color = "green bold"
    elif niveau == "DEBUG":
        color = "dim"
    else:
        color = "white"

    console.print(f"{ts} [{color}][{niveau}][/{color}] {message}")

def afficher_etat_processus(processus_id, etat, horloge, info_supplementaire=""):
    """
    Affiche l'état d'un processus.
    Couleurs: DEHORS = blanc, DEMANDEUR = jaune, DEDANS = vert.
    """
    etat_upper = etat.upper()
    if "DEHORS" in etat_upper:
        couleur_etat = "white"
    elif "DEMANDEUR" in etat_upper:
        couleur_etat = "yellow"
    elif "DEDANS" in etat_upper:
        couleur_etat = "green bold"
    else:
        couleur_etat = "cyan"

    msg = f"Processus {processus_id} | H:{horloge} | État: [{couleur_etat}]{etat}[/{couleur_etat}]"
    if info_supplementaire:
        msg += f" | {info_supplementaire}"
    
    ts = get_timestamp()
    console.print(f"{ts} {msg}")

def afficher_message(expediteur, destinataire, type_message, contenu=""):
    """
    Affiche une communication entre deux processus.
    """
    ts = get_timestamp()
    msg = f"{ts} [blue]P{expediteur}[/blue] ➔ [blue]P{destinataire}[/blue] : [bold magenta]{type_message}[/bold magenta]"
    if contenu:
        msg += f" ({contenu})"
    console.print(msg)

def afficher_tableau_etat(liste_processus):
    """
    Affiche un tableau global de l'état de tous les processus.
    liste_processus est une liste de dictionnaires avec clés: 'id', 'etat', 'horloge', 'details'
    """
    table = Table(title="État Global du Système", show_header=True, header_style="bold magenta")
    table.add_column("Processus", justify="center")
    table.add_column("Horloge", justify="center")
    table.add_column("État", justify="center")
    table.add_column("Détails", justify="left")

    for p in liste_processus:
        pid = str(p.get("id", "?"))
        horloge = str(p.get("horloge", "?"))
        etat = p.get("etat", "INCONNU").upper()
        details = str(p.get("details", ""))

        if "DEHORS" in etat:
            etat_fmt = f"[white]{etat}[/white]"
        elif "DEMANDEUR" in etat:
            etat_fmt = f"[yellow]{etat}[/yellow]"
        elif "DEDANS" in etat:
            etat_fmt = f"[green bold]{etat}[/green bold]"
        else:
            etat_fmt = f"[cyan]{etat}[/cyan]"

        table.add_row(f"P{pid}", horloge, etat_fmt, details)

    console.print(table)

def afficher_anneau(liste_ids, position_jeton=None, elu=None):
    """
    Affiche l'anneau virtuel et la position du jeton ou du leader.
    """
    elements = []
    for pid in liste_ids:
        txt = f" P{pid} "
        style = "white"
        
        if position_jeton == pid:
            txt = f" [P{pid}] 🪙 "
            style = "yellow bold"
        elif elu == pid:
            txt = f" [P{pid}] 👑 "
            style = "green bold"
            
        elements.append(f"[{style}]{txt}[/{style}]")

    anneau_str = " ➔ ".join(elements)
    # Relier le dernier au premier visuellement
    anneau_str += " ➔ (P{})".format(liste_ids[0])
    
    panel = Panel(anneau_str, title="Anneau Virtuel", expand=False, border_style="blue")
    console.print(panel)
