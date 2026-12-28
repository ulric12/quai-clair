"""Deux applications HTML autonomes. Vérification par défaut ; --ecrire pour les régénérer."""
from pathlib import Path
import argparse
from outil import atelier,comparateur

docs=Path(__file__).resolve().parent/"docs"


def pages():
    yield "comparer.html",comparateur.rendre(comparateur.exemple())
    yield "atelier.html",atelier.rendre(atelier.exemple())


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--ecrire",action="store_true",help="Remplacer les deux pages des outils dans docs/")
    opt=cli.parse_args()
    for nom,html in pages():
        dest=docs/nom
        data=html.encode("utf-8")
        if opt.ecrire:
            dest.write_bytes(data)
        elif dest.read_bytes()!=data:
            raise SystemExit("Page différente : "+nom)
        print(nom,len(data),"octets","écrits" if opt.ecrire else "conformes")
