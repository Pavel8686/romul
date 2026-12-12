"""V4.14f: переместить 10 уже обработанных PDF из scans/ в scans/processed/."""
from pathlib import Path
import shutil

ROOT = Path(".").resolve()
SCANS = ROOT / "data" / "inbox" / "scans"
PROCESSED = SCANS / "processed"
PROCESSED.mkdir(parents=True, exist_ok=True)

# 10 книг, которые уже обработаны (батч 10 + батч 11)
DONE = [
    "300 практических советов_ Справочное пособие -- Бастанов, Владимир Гаврилович -- Makroėkonomika, Moskva, Russia, 1997 -- Изд_ фирма _КУБК-а_ -- isbn13 9785855541519 -- 47aa2e5ef45c72b98a2454dde1e0e830 -- Anna’s Ar.pdf",
    "A First Course in Network Science -- Filippo Menczer, Santo Fortunato, Clayton A_ Davis -- 1, US, 2020 -- University of Cambridge ESOL Examinations; -- isbn13 9781108471138 -- 09d4dc12b16a1346a1906b3d40c550de -- An.pdf",
    "Advanced Macroeconomics -- David Romer -- McGraw-Hill advanced series in economics, New York, New York -- McGraw-Hill Companies -- isbn13 9780070536678 -- 22552bd94a65ed686aeb2e7650c2aaf2 -- Anna’s Archive.pdf",
    "Coding for Python Volume 37_ Master Python and expand your -- Various -- 37, 2019 -- 092340ddc5542c3ca4133de8bcf50efd -- Anna’s Archive.pdf",
    "Django  Практика создания Web-сайтов на Python -- Дронов, Владимир Александрович -- Санкт-Петербург, Russia, 2016 -- БХВ-Петербург -- isbn13 9785977504218 -- 5ec93f42d3fcd29538ae909ad2f602ac -- Anna’s Archive.pdf",
    "Econometric Python_ Harnessing Data Science for Economic -- Hayden Van Der Post -- 2024 -- Independently Published -- f7aac94637d6e51ac593f20b779d309f -- Anna’s Archive.pdf",
    "Ethical Hacking with Python_ Developing Cybersecurity Tools -- Nate Phoetean -- 2024 -- Independently Published -- 22af9c79791bac3117e8eb9be73feb0d -- Anna’s Archive.pdf",
    "From Zero To Hero_ Mastering Python Programming -- ,,,,, -- 2023 -- Independently published -- ce2106f5f18d94f913a463af2f500eb3 -- Anna’s Archive.pdf",
    "Hacker_ Hack The System - The _Ethical_ Python Hacking Guide -- Takehiro Kanegi, Alice Schwartz -- 4, 2024 -- Reactive Publishing -- b05b912f59f8263c24fcdba532400630 -- Anna’s Archive.pdf",
    "Hacking mit Python_ Fehlersuche, Programmanalyse, Reverse -- Justin Seitz -- 1_ Aufl, Heidelberg, 2009 -- dpunkt Verlag -- isbn13 9783898646338 -- f0a11525725785a3bd09e5b927140808 -- Anna’s Archive.pdf",
]

moved = 0
for name in DONE:
    src = SCANS / name
    if not src.exists():
        print(f"  SKIP: нет файла {name[:60]}...")
        continue
    dest = PROCESSED / name
    if dest.exists():
        import time as _t
        dest = PROCESSED / f"{src.stem}_{int(_t.time())}{src.suffix}"
    try:
        shutil.move(str(src), str(dest))
        moved += 1
        print(f"  OK: {name[:60]}...")
    except Exception as e:
        print(f"  FAIL: {name[:60]}...: {e}")

print(f"\nПеремещено: {moved} / {len(DONE)}")
print(f"Осталось в scans/: {len(list(SCANS.glob('*.pdf')))}")