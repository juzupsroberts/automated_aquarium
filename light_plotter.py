import time
import mysql.connector
import matplotlib.pyplot as plt         # figūras, interaktivais rezims un pauzes
from matplotlib.lines import Line2D     # leģendas un linijas leģendu lodziņā
import matplotlib.dates as mdates       # uz x asi datums/laiks

# ==== Robezvertibas ===
NIGHT_TRESH = 380
MORNING_TRESH = 450
EVENING_TRESH = 500
DAY_START_TRESH = 750

# ==== Grafikam ====
N_POINTS = 20 # attelotie punkti uz x ass
last_id = None # Pēdējā uzzīmētā db ieraksta id (nepieciesams id drukasanai terminali)

db = mysql.connector.connect( #pievienosanas datubazei
    host="iot01.its.liepu.edu.lv",
    user="iot01",
    passwd="KeuCO5hWe1LCXgr",
    database="iot01",
    autocommit=True
)
cur = db.cursor(buffered=True)     # Buffered kursors nozime ka visu select ielasa uzreiz atmiņā nelasot tos pa vienam
plt.ion()                          # ieslēdz interaktīvo režīmu (grafiks var atjaunoties)
fig, ax = plt.subplots(figsize=(10, 5))  # Izveido figūru un asis ar noteiktu izmēru

# merijumu līnijas
raw_line,  = ax.plot([], [], label="Raw", alpha=0.35)     # Tukša līnija raw datiem (sākumā nav punktu)
filt_line, = ax.plot([], [], label="Filtered", linewidth=2)  # Tukša līnija filtrētajiem datiem

# Threshold līnijas
ax.axhline(DAY_START_TRESH, color='green',  lw=1.2, ls='--', alpha=0.7)   # Horizontāla līnija “DAY”
ax.axhline(MORNING_TRESH,   color='orange', lw=1.2, ls='--', alpha=0.7)   # “MORNING”
ax.axhline(EVENING_TRESH,   color='purple', lw=1.2, ls='--', alpha=0.7)   # “EVENING”
ax.axhline(NIGHT_TRESH,     color='black',  lw=1.2, ls='--', alpha=0.7)   # “NIGHT”

#  merijumu legend
data_legend = ax.legend(
    handles=[raw_line, filt_line],        # leģendā parāda tikai šīs 2 datu līnijas
    loc="upper left",                     # atrašanās vieta
    bbox_to_anchor=(1.03, 1.00),          # nobīda leģendu ārpus grafika pa labi (x>1)
    borderaxespad=0.0,                    # bez papildus atstarpes
    frameon=True                          # rāmītis ap leģendu
)

# THRESHOLDS legend
thresh_handles = [                        # izveidoti “handles” leģendai, handles ir saraksts ar objektiem
    Line2D([0], [0], color='green',  lw=2, ls='--', label=f"DAY ({DAY_START_TRESH})"),
    Line2D([0], [0], color='orange', lw=2, ls='--', label=f"MORNING ({MORNING_TRESH})"),
    Line2D([0], [0], color='purple', lw=2, ls='--', label=f"EVENING ({EVENING_TRESH})"),
    Line2D([0], [0], color='black',  lw=2, ls='--', label=f"NIGHT ({NIGHT_TRESH})")
]
thresh_legend = ax.legend(
    handles=thresh_handles,               # Leģenda sliekšņu līnijām
    loc="upper left",                     # atrašanās vieta
    bbox_to_anchor=(1.03, 0.85),          # Zemāk par data legend
    borderaxespad=0.0,                    # bez papildus atstarpes
    frameon=True,                         # rāmītis
    fontsize="small"                      # mazāks fonts, lai ietilpst
)

# Atgriež data legend (jo pēdējais ax.legend aizstājot iepriekšējo) pec matplotlib dokumentacijas, ta darbojas legend()
ax.add_artist(data_legend)                # Pievieno data_legend atpakaļ kā “artist”, lai būtu 2 leģendas

# izveido papildus vietu leģendām ārpus grafika
fig.subplots_adjust(left=0.18, right=0.80)  # Samazina grafika platumu, atstāj vietu leģendām

ax.set_title("Gaismas sensora datu filtresana")  # grafika virsraksts
ax.set_xlabel("Laiks")                           # X ass nosaukums
ax.set_ylabel("Gaismas limena vertibas")         # Y ass nosaukums
ax.grid(True)                                    # režģis, lai vieglāk nolasīt

ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M:%S"))  # formatē laiku x asī kā HH:MM:SS

while True:                                                     # Bezgalīgs atjaunošanas cikls
    cur.execute("SELECT IFNULL(MAX(id), 0) FROM light_value")   # Atrod lielāko id tabulā (ja tukša tad 0)
    max_id = cur.fetchone()[0]                                  # Paņem rezultātu, vienu vērtību
    print(f"ID:{max_id}")                                       # Diagnostika terminalī, lai redzētu vai tiek pievienoti jauni dati datubāzē

    # paņem pēdējos n ierakstus un apgriež augošā secībā
    cur.execute("""
        SELECT id, ts, raw, filtered
        FROM (
            SELECT id, ts, raw, filtered
            FROM light_value
            ORDER BY ts DESC, id DESC
            LIMIT 20
        ) t
        ORDER BY ts ASC, id ASC;
    """)                                                        # paņem jaunākos 20, ārā sakārto uz vecaks > jauns
    rows = cur.fetchall()                                       # paņem visus atlasītos ierakstus, ieliek rows

    if rows:                                                    # ja ir vismaz viens ieraksts
        newest_id = rows[-1][0]                                 # paņem jaunākā punkta id

        #  pārzīmē tikai tad, ja ir jauns punkts
        if newest_id != last_id:                                # Ja DB ir pienācis jauns id
            last_id = newest_id                                 # Atjauno pedejo id

            times = [r[1] for r in rows]                        # Izvelk ts (timestamp) sarakstu x asij
            raw   = [r[2] for r in rows]                        # Izvelk tiras ADC vērtības
            filt  = [float(r[3]) for r in rows]                 # Izvelk filtrēto vevrtibu, to parveido par float

            raw_line.set_data(times, raw)                       # Ieliek jaunus datus tiro vertibu (raw)  līnijā
            filt_line.set_data(times, filt)                     # Ieliek jaunus datus filtrētajā līnijā

            # X ass, vecākais -> jaunākais, jaunākais vienmēr labajā pusē
            ax.set_xlim(times[0], times[-1])                    # X ass logs: no pirmā līdz pēdējam

            # Y ass, 'auto zoom' uz šo logu, lai labāk redzētu izmaiņas
            all_vals = raw + filt                               # apvieno visus punktus, lai rēķinātu kopējo diapazonu
            ymin = min(all_vals)                                # minimālā vērtība šajā logā
            ymax = max(all_vals)                                # maksimālā vērtība šajā logā

            # ja signāls gandrīz nemainās, uzliec minimālo logu, lai nebūtu “resna līnija”
            min_span = 30.0                                     # y ass minimalais augstums, lai nav plakans
            span = ymax - ymin                                  # reālais diapzons šajā logā tajā brīdī
            if span < min_span:                                 # Ja diapazons pārāk mazs
                mid = (ymin + ymax) / 2.0                       # aprekina kada augstumā atrodas līnija
                ymin = mid - min_span / 2.0                     # Uzliek ka tākā minimalais augstums ir 30 tad
                ymax = mid + min_span / 2.0                     # lai simetriski būtu pa vidu

            else:                                               # Ja diapazons normāls
                margin = span * 0.15                            # Pieliek klat 15% rezervi, lai līnijas neiet pa grafika malu
                ymin -= margin                                  # Paplašina uz leju
                ymax += margin                                  # Paplašina uz augšu

            ax.set_ylim(ymin, ymax)                             # Iestata Y ass logu, matplot ignore automatisko y scale

            fig.canvas.draw()                                   # canvas ir matplot lib objekts, uzzime figuru, sagatavo priekš atjaunošanas
            fig.canvas.flush_events()                           # atjauno grafika logu ar sagatavoto figuru

    # atjaunošana 1x sekundē
    plt.pause(1.0)
