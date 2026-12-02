# Analiza geometrije krila

Mala desktop aplikacija za pregled geometrije trapezoidnog krila i nekoliko osnovnih pokazatelja leta. Unesite dimenzije i uslove analize, pa otvorite kartice **Proračun**, **Analiza** i **Izveštaj** za rezultate.

## Pokretanje

Potrebni su Python 3, Tkinter i Matplotlib. Tkinter se obično instalira uz Python; na Debian/Ubuntu sistemima može se dodati paketom `python3-tk`.

```sh
python -m pip install -r requirements.txt
python app.py
```

Proračunsko jezgro je napisano u C++. Aplikacija će pokušati da ga učita pri pokretanju, a ako biblioteka nije dostupna, koristiće Python implementaciju. C++ biblioteku možete napraviti i ručno:

- Linux: `./build.sh` (potreban je `g++`)
- Windows: `build.bat` (potreban je MinGW g++)

## Šta prikazuje

- površinu, suženje, srednju aerodinamičku tetivu i izduženost krila;
- opterećenje krila i procenu brzine sloma;
- osnovne veličine atmosfere prema ISA modelu, uz zadato odstupanje temperature;
- grafikone i izveštaj koji se mogu sačuvati kao PDF ili tekst.

Ulazne podatke možete sačuvati i ponovo učitati u JSON formatu. Brojevi mogu biti uneti sa decimalnom tačkom ili zarezom.

> Rezultati su namenjeni za informativnu analizu i proveru proračuna. Ne predstavljaju sertifikovan projektni alat.
