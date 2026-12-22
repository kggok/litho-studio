# Litho Studio

**Litho Studio** to lokalna aplikacja do przygotowywania zdjęć do druku litofanii 3D. Umożliwia wczytywanie zdjęć, ich niedestrukcyjną obróbkę oraz generowanie rzeczywistej, zamkniętej geometrii płaskiej litofanii i eksportowanie jej do pliku STL.

Przetwarzanie zdjęć i generowanie geometrii odbywają się lokalnie na komputerze. Aplikacja nie wysyła zdjęć do zewnętrznych usług.

## Wymagania

- Python 3.12 lub nowszy;
- Windows, macOS lub Linux.

## Uruchamianie aplikacji

### Szybkie uruchomienie

Do uruchomienia aplikacji możesz użyć przygotowanego skryptu:

- **macOS:** uruchom plik `scripts/Start_Litho_Studio.command`. Skrypt utworzy środowisko `.venv`, jeśli jeszcze go nie ma, sprawdzi i w razie potrzeby zainstaluje zależności, a następnie uruchomi aplikację w przeglądarce. Nie zamykaj okna Terminala podczas korzystania z aplikacji.
- **Windows:** uruchom plik `scripts\Start_Litho_Studio.bat`. Skrypt preferuje program `py`, utworzy środowisko `.venv`, jeśli jeszcze go nie ma, sprawdzi zależności i uruchomi aplikację lokalnie.

Aby zakończyć działanie aplikacji, przejdź do okna terminala, w którym została uruchomiona, i naciśnij `Ctrl+C`.

Jeśli macOS blokuje uruchomienie pliku `.command`, otwórz Terminal w katalogu projektu i wykonaj:

```bash
chmod +x scripts/Start_Litho_Studio.command
```

Następnie spróbuj ponownie uruchomić plik. Możesz też kliknąć go prawym przyciskiem myszy i wybrać **Otwórz**. Jeśli Windows wyświetli ostrzeżenie SmartScreen, uruchom skrypt tylko wtedy, gdy pochodzi z zaufanego katalogu projektu.

### Ręczne uruchomienie w systemie Windows

Otwórz PowerShell w katalogu projektu i wykonaj kolejno:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Jeśli PowerShell blokuje aktywowanie środowiska, możesz uruchomić aplikację bez jego aktywowania:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

### Ręczne uruchomienie w systemie macOS

Otwórz Terminal w katalogu projektu i wykonaj kolejno:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Po uruchomieniu Streamlit otworzy aplikację w przeglądarce. Serwer działa lokalnie na komputerze.

## Przygotowanie zdjęcia

Wczytaj zdjęcie w formacie JPG, JPEG lub PNG. Następnie skorzystaj z panelu bocznego, aby dostosować jego wygląd, oraz z narzędzi kadrowania, aby ustawić proporcje, rozmiar i położenie kadru.

Możesz dodać kilka zdjęć w tym samym oknie wyboru. Gdy wczytanych jest więcej niż jedno, wybierz aktywne zdjęcie z listy nad kadrowaniem. Ustawienia kadru są zapamiętywane osobno dla każdej zawartości zdjęcia; nowy obraz zaczyna od pełnej szerokości kadru i środkowego położenia. Wysokość litofanii jest przeliczana z aktualnie wybranego, przetworzonego kadru.

Oryginalny plik pozostaje niezmieniony. Dostępne presety obróbki zdjęć zapewniają gotowe ustawienia początkowe, które można później dowolnie zmieniać ręcznie. Opcja **Przywróć oryginał** resetuje obróbkę, odbicia obrazu i ustawienia kadrowania. Edytor umożliwia porównanie zdjęcia przed obróbką i po niej.

## Generowanie litofanii 3D

1. Przygotuj i wykadruj zdjęcie w edytorze. Domyślnie generator korzysta z przetworzonego obrazu w skali szarości. Możesz również wybrać oryginalne zdjęcie po kadrowaniu.
2. W sekcji **LITOFANIA 3D** wybierz opcjonalny preset geometrii, a następnie ustaw szerokość, zakres grubości, szerokość obramowania i rozdzielczość geometrii.
3. Wysokość jest domyślnie obliczana na podstawie proporcji zdjęcia. Po wyłączeniu automatycznego zachowywania proporcji i wpisaniu niedopasowanej wysokości aplikacja ostrzeże, że zdjęcie zostanie rozciągnięte, i poprosi o potwierdzenie.
4. Wygeneruj model, obejrzyj go i obróć w podglądzie 3D, a następnie pobierz plik STL.

### Domyślne parametry geometrii

- Czarne piksele są odwzorowywane jako miejsca o maksymalnej grubości: **3,0 mm**.
- Białe piksele są odwzorowywane jako miejsca o minimalnej grubości: **0,8 mm**.
- Domyślna szerokość obramowania wynosi **2,0 mm**. Obramowanie jest płaskim marginesem o minimalnej grubości.
- Domyślna rozdzielczość geometrii wynosi **0,4 mm na próbkę**.

Rozdzielczość geometrii wpływa na szczegółowość i rozmiar siatki 3D. **Nie jest tym samym co wysokość warstwy ustawiana w slicerze.** Limit liczby próbek ogranicza zużycie pamięci. Jeśli aplikacja zmniejszy szczegółowość siatki, wyświetli odpowiednie ostrzeżenie.

Podgląd przedstawia wygenerowaną geometrię. Odcienie szarości są wyliczane na podstawie rzeczywistej grubości poszczególnych wierzchołków, aby ułatwić odczytanie obrazu. Sposób cieniowania nie zmienia geometrii ani eksportowanego pliku STL.

Presety obróbki zdjęcia i presety geometrii działają niezależnie od siebie. Presety geometrii są początkowymi, nieskalibrowanymi ustawieniami — nie stanowią rekomendacji dla konkretnej drukarki ani filamentu. Przed wykorzystaniem ich w produkcji należy ocenić wyniki rzeczywistych wydruków testowych.

### Kontrola modelu i jakość wydruku

Aplikacja sprawdza między innymi wymiary modelu, szczelność siatki, orientację ścian, dodatnią objętość oraz obecność zdegenerowanych trójkątów. Ostrzeżenia dotyczące zdjęcia i geometrii pomagają wykryć potencjalne problemy, ale nie gwarantują poprawnego wydruku.

Rzeczywisty rezultat zależy również od drukarki, filamentu, orientacji modelu na stole oraz ustawień użytych w slicerze.

## Testy

Geometrię modelu tworzy i sprawdza biblioteka Trimesh, a interaktywny podgląd 3D wykorzystuje Plotly. Obie biblioteki są instalowane razem z pozostałymi zależnościami z pliku `requirements.txt`.

Aby uruchomić zestaw testów, w aktywnym środowisku `.venv` wykonaj:

```bash
python -m pytest
```

Testy obejmują między innymi generowanie syntetycznych obrazów testowych, kontrolę geometrii oraz eksport i ponowne wczytanie pliku STL.

## Zakres obecnej wersji

Obecna wersja obsługuje płaskie litofanie. Nie zawiera jeszcze funkcji AI, litofanii zakrzywionych, automatycznego projektowania ramek ani generatorów innych typów produktów.
