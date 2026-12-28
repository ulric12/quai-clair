# QuaiClair — Where’s lift 3088?

[**Read the case study**](https://ulric12.github.io/quai-clair/en.html) · [Compare files](https://ulric12.github.io/quai-clair/comparer.html#dec) · [Six-page report, French with English abstract](docs/quai-clair-01.pdf) · [Français](README.md)

<img src="docs/3088.svg" alt="Cutaway drawing of platform lift 3088, not to scale." width="440">

On 27 December 2026, four SNCF snapshots list lift 3088 as out of service (“KO”). Train Nomade, an independent site that archives these reports, has no row for the lift that day, not even one marked `ABSENT`.

**The missing link is its station.** [Train Nomade’s documentation](https://trainnomade.fr/donnees/ascenseurs-gares/) now explains that a station must be listed with a UIC code for its equipment to be included. If no reading qualifies during a day, the equipment has no row for that day. By contrast, if a device drops off the list during the day, the file records a change to `ABSENT`.

Across 35 available days between 22 November and 27 December, **the same five lift IDs appear in all 135 SNCF snapshots and in none of the daily files**. Their three station keys are missing from the archived directories. Applying the published criterion to our snapshots reproduces each daily set exactly: 90,085 equipment-days retained out of 90,260. The difference is five lifts repeated across 35 days, not 175 incidents.

Our directory snapshots may differ from those used by the service. There is no daily file for 6 December. Only 23 daily files report 24 readings. Agreement on identifiers says nothing about physical availability, actual service or what passengers saw.

[Five IDs and evidence](docs/preuves/anciens_liens.csv) · [Daily check](docs/preuves/perimetre.csv) · [39 transitions](docs/preuves/mouvements.csv) · [Full method, FR](METHODE.md).

## Try it locally

[Download the reading edition](https://github.com/ulric12/quai-clair/releases/download/v1.0.1/QuaiClair-lecture.zip), extract the archive and open `en.html` in a recent browser. The two tools use French labels. No server, account or file upload is required.

- **Compare files** replays 27 December. **Référence A** is the baseline. **Absents de B** are missing downstream; **Nouveaux dans B** are new. Expect 2,583 vs 2,578 IDs, five missing, none new. The two-file tool shows raw differences; a separate script checks the station rule.
- **15 juin**: the same 2,648 IDs but 16 station values change. **7 août · Matin et midi** should fail: five other IDs have both OK and KO in the noon snapshot. **Matin et soir** has no inventory difference.
- [Atelier](https://ulric12.github.io/quai-clair/atelier.html#fiche-b059d023-ffea-4458-b909-289119e0c349): review dated XML evidence. **Mon suivi** exports notes; save them before leaving. Historical associations are not current station assignments.

## Reproduce offline

From this repository or the [full release](https://github.com/ulric12/quai-clair/releases/download/v1.0.1/QuaiClair-1.0.1.zip), with Python 3.11+ including SQLite:

```sh
python -B verifier.py
python -B -m unittest
python -B reconstruire.py
```

For each Paris day we compare the union of SNCF snapshot IDs against the first daily reading and every change, including removals. The post-confirmation check in `perimetre.py` filters each snapshot before taking that union. The original, narrower test used only equipment with a stable station key. Three days and the five IDs were known before extending the comparison to the other 32. This is not a prospective evaluation.

[Raw counts](docs/preuves/jours.csv) · [Input URLs and checksums](docs/preuves/sources.csv) · [31 historical inventories](docs/preuves/archives.csv) · [Report source](publication/README.md).

Independent technical study. Not a journey planner or a live accessibility service. Data: SNCF Gares & Connexions via the French National Access Point; Ascenseurs des gares : [Train Nomade](https://trainnomade.fr/donnees/ascenseurs-gares/), d’après l’état de fonctionnement des équipements publié par la SNCF; [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright). [Component licences](NOTICE.md).
