"""Rend cohérentes les données fictives d'un fichier d'espace d'exemple (.grist) : chaque personne citée par son nom
dans les réunions, les points, les actions, les signalements ou la météo reçoit une fiche dans l'annuaire (Personnes),
pour que les colonnes de lien (…_fiche) se remplissent et montrent les passerelles entre outils.
Rien n'est retiré ni renommé. Usage : python3 harmoniser_exemples.py fichier-exemple.grist [...]"""
import re, sqlite3, sys, unicodedata

SOURCES = [('Reunions', 'Animation', False), ('Reunions', 'Secretariat', False), ('Reunions', 'Participants', True), ('Reunions', 'Excuses', True),
           ('Points', 'Porteur', False), ('Actions_reunion', 'Responsable', False),
           ('Signalements', 'Responsable', False), ('Signalements', 'Signale_par', False), ('Meteo', 'Saisi_par', False)]
EXCLUS = {'tous', 'toutes', 'équipe', 'tout le monde', 'vous (démonstration)', 'direction', 'chefs de service', 'encadrement'}


def adresse(nom):
    s = unicodedata.normalize('NFD', nom).encode('ascii', 'ignore').decode().lower()
    return '.'.join(re.findall(r'[a-z]+', s)) + '@exemple.fr'


def main(chemin):
    c = sqlite3.connect(chemin)
    tables = {r[0] for r in c.execute('select tableId from _grist_Tables')}
    if 'Personnes' not in tables:
        print(chemin, ': pas de table Personnes'); return
    cols = {r[1] for r in c.execute('pragma table_info("Personnes")')}
    connus = {(r[0] or '').strip().lower() for r in c.execute('select Nom from Personnes')}
    noms = []
    for t, col, liste in SOURCES:
        if t not in tables or col not in {r[1] for r in c.execute(f'pragma table_info("{t}")')}:
            continue
        for (v,) in c.execute(f'select "{col}" from "{t}"'):
            for n in (re.split(r'[,;\n]', v or '') if liste else [v or '']):
                n = n.strip()
                if n and '@' not in n and n.lower() not in EXCLUS and n.lower() not in connus:
                    connus.add(n.lower()); noms.append(n)
    mail = 'Email_saisi' if 'Email_saisi' in cols else ('Email' if 'Email' in cols else None)
    m = c.execute('select max(id), max(manualSort) from Personnes').fetchone()
    nid, pos = (m[0] or 0) + 1, (m[1] or 0) + 1
    for n in noms:
        champs = {'id': nid, 'Nom': n, 'manualSort': pos}
        if mail:
            champs[mail] = adresse(n)
        c.execute(f'insert into Personnes ({",".join(chr(34) + k + chr(34) for k in champs)}) values ({",".join("?" for _ in champs)})', list(champs.values()))
        nid += 1; pos += 1
    c.commit()
    c.execute('VACUUM')
    c.close()
    print(chemin, ':', (str(len(noms)) + ' fiche(s) ajoutée(s) : ' + ', '.join(noms)) if noms else 'rien à faire')


if __name__ == '__main__':
    for f in sys.argv[1:]:
        main(f)
