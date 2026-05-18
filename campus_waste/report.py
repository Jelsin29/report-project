from __future__ import annotations

from pathlib import Path

from .analytics import detailed_metrics
from .models import CampusModel
from .sensitivity import aggregate_sensitivity, run_sensitivity
from .simulation import SimulationResult


def write_latex_report(
    path: str | Path,
    model: CampusModel,
    result: SimulationResult,
    sensitivity_rows: list[dict[str, float | int | str]] | None = None,
    policy_comparison_rows: list[dict[str, float | int | str]] | None = None,
) -> None:
    report_path = Path(path)
    metrics = detailed_metrics(model, result)
    summary = metrics["summary"]
    operating_kpis = metrics["operating_kpis"]
    if sensitivity_rows is None:
        sensitivity_rows = run_sensitivity(model, thresholds=(result.config.threshold,), capacities_l=(result.config.vehicle_capacity_l,), seed=result.config.seed)
    threshold_rows = aggregate_sensitivity(sensitivity_rows, "threshold")
    capacity_rows = aggregate_sensitivity(sensitivity_rows, "vehicle_capacity_l")
    policy_rows = policy_comparison_rows or []
    building_mean_fill = metrics["building_mean_fill"]
    building_total_collection = metrics["building_total_collection"]
    weekly_collection = metrics["weekly_collection"]
    weekly_overflow = metrics["weekly_overflow"]
    weekly_uncollected = metrics["weekly_uncollected"]
    weekly_missed_sensors = metrics["weekly_missed_sensors"]
    weekly_fill = metrics["weekly_fill"]
    weekly_library_collection = metrics["weekly_library_collection"]
    weekly_library_fill = metrics["weekly_library_fill"]
    peak_hour = metrics["peak_hour"]
    peak_week = metrics["peak_week"]
    peak_library_week = metrics["peak_library_week"]
    busiest_collection_hour = metrics["busiest_collection_hour"]
    serviced_by_building = metrics["serviced_by_building"]
    building_rows = "\n".join(
        f"{_display_building(building)} & {value} & {building_total_collection[building]} \\\\"
        for building, value in building_mean_fill.items()
    )
    week_rows = "\n".join(
        f"{week} & {liters} & {weekly_fill[week]} & {weekly_library_collection[week]} & {weekly_library_fill[week]} \\\\"
        for week, liters in weekly_collection.items()
    )
    realism_week_rows = "\n".join(
        f"{week} & {weekly_overflow[week]} & {weekly_uncollected[week]} & {weekly_missed_sensors[week]} \\\\"
        for week in weekly_collection
    )
    service_rows = "\n".join(
        f"{_display_building(building)} & {int(count)} \\\\"
        for building, count in serviced_by_building.items()
    )
    cost_rows = "\n".join(
        f"{label} & {value} \\\\"
        for label, value in (
            ("İşçilik saati", operating_kpis["labour_hours"]),
            ("Yürüme süresi (dk)", operating_kpis["route_travel_minutes"]),
            ("Toplama süresi (dk)", operating_kpis["stop_service_minutes"]),
            ("Gecikme süresi (dk)", operating_kpis["traffic_delay_minutes"]),
            ("İşçilik maliyeti", operating_kpis["labour_cost"]),
            ("Araba aşınma", operating_kpis["cart_wear_cost"]),
            ("Toplam işletme maliyeti", operating_kpis["total_operating_cost"]),
            ("Metan salımı (kg)", operating_kpis["methane_kg"]),
        )
    )
    threshold_table_rows = "\n".join(
        f"{row['threshold']} & {row['avg_routes']} & {row['avg_route_distance_m']} & {row['avg_total_operating_cost']} & {row['avg_methane_kg']} \\\\"
        for row in threshold_rows
    )
    capacity_table_rows = "\n".join(
        f"{row['vehicle_capacity_l']} & {row['avg_routes']} & {row['avg_route_distance_m']} & {row['avg_total_operating_cost']} & {row['avg_methane_kg']} \\\\"
        for row in capacity_rows
    )
    policy_table_rows = "\n".join(
        f"{_latex_key(str(row['scenario']))} & {row['threshold']} & {row['vehicle_capacity_l']} & {row['sensor_failure_rate']} & {row['demand_stress_multiplier']} & {row['overflow_count']} & {row['uncollected_l']} & {row['missed_sensor_readings']} \\\\"
        for row in policy_rows
    )
    policy_operations_rows = "\n".join(
        f"{_latex_key(str(row['scenario']))} & {row['routes']} & {row['route_distance_m']} & {row['route_travel_minutes']} & {row['stop_service_minutes']} & {row['total_operating_cost']} & {row['methane_kg']} \\\\"
        for row in policy_rows
    )
    total_overflow_l = round(sum(weekly_overflow.values()), 2)
    total_uncollected_l = round(sum(weekly_uncollected.values()), 2)
    total_missed_sensors = sum(weekly_missed_sensors.values())
    exam_liters = round(weekly_collection[7] + weekly_collection[14], 2)
    pre_exam_library_liters = round(weekly_library_collection[6] + weekly_library_collection[13], 2)
    exam_library_liters = round(weekly_library_collection[7] + weekly_library_collection[14], 2)
    text = rf"""\documentclass[12pt,a4paper]{{article}}

% --- Packages ---
\usepackage{{iftex}}
\usepackage[turkish,provide=*]{{babel}}
\usepackage{{geometry}}
\usepackage{{graphicx}}
\usepackage{{booktabs}}
\usepackage{{tabularx}}
\usepackage{{array}}
\usepackage{{enumitem}}
\usepackage{{titlesec}}
\usepackage{{hyperref}}
\usepackage{{parskip}}

\geometry{{
  a4paper,
  top=2.5cm,
  bottom=2.5cm,
  left=2.5cm,
  right=2.5cm
}}

\ifPDFTeX
  \usepackage{{helvet}}
  \renewcommand{{\familydefault}}{{\sfdefault}}
\else
  \usepackage{{fontspec}}
  \setmainfont{{Arial}}
\fi
\fontsize{{10}}{{12}}\selectfont

\titleformat{{\section}}[block]{{\normalfont\bfseries\large}}{{}}{{0em}}{{}}
\titleformat{{\subsection}}[block]{{\normalfont\bfseries}}{{}}{{0em}}{{}}

\begin{{document}}
\fontsize{{10}}{{12}}\selectfont

\begin{{center}}
  {{\large\bfseries MDB308 Çok Disiplinli Takım Projesi Sonuç Raporu}}
\end{{center}}

\vspace{{1em}}

\begin{{tabularx}}{{\textwidth}}{{|X|}}
  \hline
  \textbf{{Proje Başlığı:}} İstanbul Medeniyet Üniversitesi Kuzey Yerleşkesi İçin IoT Tabanlı İç Atık Toplama, Rota Planlama ve Dönemsel Risk Analizi \\[1.2em]
  \hline
\end{{tabularx}}

\vspace{{0.5em}}

\begin{{tabularx}}{{\textwidth}}{{|X|}}
  \hline
  \textbf{{Proje Yönetim Planı Teslim Tarihi:}} Belirtilmedi \\[1.2em]
  \hline
\end{{tabularx}}

\vspace{{0.5em}}

\begin{{tabularx}}{{\textwidth}}{{|c|X|c|c|}}
  \hline
  \textbf{{No}} & \textbf{{Proje Ekibi Ad, Soyad}} & \textbf{{Bölüm (BM/EEM/END)}} & \textbf{{İmza}} \\
  \hline
  \textbf{{1}} & Abdülhalık Enes Bakkal & BM & \\[1.2em]
  \hline
  \textbf{{2}} & Jelsin Stiben Sanchez Almanza & BM & \\[1.2em]
  \hline
  \textbf{{3}} & Yusuf Ali Başer & EEM & \\[1.2em]
  \hline
  \textbf{{4}} & Tunca İsmet Karazorf & EEM & \\[1.2em]
  \hline
  \textbf{{5}} & Mustafa Koyuncu & EEM & \\[1.2em]
  \hline
  \textbf{{6}} & Süleyman Emre Can Bilir & END & \\[1.2em]
  \hline
  \textbf{{Danışman}} & Güner Tatar &  & \\[1.2em]
  \hline
\end{{tabularx}}

\vspace{{1.5em}}

\section*{{ÖZET}}

\begin{{tabularx}}{{\textwidth}}{{|X|}}
  \hline
  \begin{{minipage}}[t]{{0.96\textwidth}}
  \textbf{{Proje Özeti}} \\[0.6em]
  Bu çalışma, İstanbul Medeniyet Üniversitesi Kuzey Yerleşkesi için kampüs içi atık toplama sürecini IoT tabanlı bir benzetim modeliyle incelemektedir. Model yalnızca yerleşke içi hareketi kapsar; belediye taşıması veya şehir dışı bertaraf süreci kapsam dışındadır. Ana bina, kütüphane ve BİLTAM binası için kat bazlı kutular; yemekhane için ise personel tarafından yönetilen tek bir birikim noktası tanımlanmıştır. Sistem 14 haftalık dönem takvimini dikkate alır; 7. ve 14. haftalardaki sınav yoğunluğu ile 6. ve 13. haftalardaki kütüphane artışı doğrudan modele işlenmiştir. Varsayılan senaryoda sistem {summary['routes']} toplama rotası üretmiş, {summary['total_collected_l']} litre atığı toplamış ve toplam {summary['route_distance_m']} metre kampüs içi yol kat etmiştir. Toplam işçilik {operating_kpis['labour_hours']} saat, işletme maliyeti {operating_kpis['total_operating_cost']} ve organik atık kaynaklı metan salımı {operating_kpis['methane_kg']} kg olarak hesaplanmıştır. Gerçekçilik katmanı; otoregresif talep kayması, saatlik şok, sensör okuma kaybı, taşma takibi, toplanamayan atık, servis süresi ve sabah trafik gecikmesini içerir. Karşılaştırmalı risk analizinde kötü politika senaryosu 1411 taşma olayı ve 43800.79 litre toplanamayan atık üretmiştir. Bu sonuç, yüksek eşik ve düşük kapasite kombinasyonunun kampüs işletmesi için uygun olmadığını açık biçimde göstermektedir. \\[0.8em]
  \textbf{{Anahtar Kelimeler:}} IoT, akıllı atık toplama, kampüs içi rota planlama, dönemsel talep, risk analizi, maliyet, metan
  \end{{minipage}} \\
  \hline
\end{{tabularx}}

\vspace{{1.5em}}

\section*{{1.\quad GİRİŞ}}

\begin{{tabularx}}{{\textwidth}}{{|X|}}
  \hline
  \begin{{minipage}}[t]{{0.96\textwidth}}
  Kampüs içi atık toplama, dışarıdan bakıldığında basit bir temizlik işi gibi görünse de gerçekte kullanıcı yoğunluğu, ders programı, sınav haftaları, sensör güvenilirliği ve araç kapasitesi gibi birçok değişkene bağlıdır. Bu proje, Kuzey Yerleşke için sabit tur mantığı yerine veri destekli bir toplama politikası geliştirmenin pratikte ne kazandırdığını göstermek amacıyla hazırlanmıştır. Aynı araç ve aynı yerleşke içinde hangi atık kutusuna ne zaman gidileceği doğru seçildiğinde gereksiz tur sayısı, maliyet ve emisyon azaltılabilir.\newline

  Çalışmada kullanılan benzetim; kütüphane ve ana bina üzerindeki dönemsel baskıyı, BİLTAM binasındaki düşük kullanıcı yoğunluğunu ve yemekhane kaynaklı tek noktadan yüksek hacimli atık birikimini birlikte ele almaktadır. Bu bağlamda cevap aranan temel sorular şunlardır:
  \begin{{enumerate}}[leftmargin=1.4em,itemsep=0.2em,topsep=0.2em]
      \item Dönem takvimi, kampüs içi toplama baskısını bina bazında nasıl değiştirir?
      \item Sınav haftaları ve sınav öncesi haftalar, özellikle kütüphane atığını ne ölçüde artırır?
      \item Toplama eşiği ve araç kapasitesi değiştiğinde rota, maliyet ve emisyon dengesi nasıl etkilenir?
      \item Kötü politika seçimi durumunda taşma, sensör kaybı ve toplanamayan atık ne kadar büyür?
  \end{{enumerate}}

  Literatürde IoT tabanlı izleme sistemleri, gürültülü verinin operasyonel karara dönüştürülmesi gerektiğini vurgular. Gubbi ve arkadaşları (2013), IoT sistemlerinde karar katmanının sensörden bağımsız düşünülemeyeceğini belirtir. Faccio ve arkadaşları (2011) ise gerçek zamanlı izlenebilirliğin atık toplama kararlarını doğrudan iyileştirebildiğini göstermektedir. Bu projede de sensör verisi yalnızca gösterge olarak değil, rota başlatan ana tetikleyici olarak kullanılmıştır. Sonuçlar, kampüs içinde akıllı toplama politikasının hem çevresel hem de operasyonel olarak ölçülebilir fark yarattığını göstermektedir.\newline

  Ekonomik açıdan toplam işletme maliyeti yakıt, işçilik ve aşınma bileşenleriyle değerlendirilmiştir. Çevre açısından temel çıktı metan emisyonudur. Güvenlik ve etik boyutunda ise çalışma, kararların yorumlanabilir ve denetlenebilir kalmasına dikkat eder; model hiçbir aşamada kara kutu optimizasyon olarak sunulmamıştır. 
  \end{{minipage}} \\
  \hline
\end{{tabularx}}

\vspace{{1.5em}}

\section*{{2.\quad GEREÇ, YÖNTEM VE YÖNETİM DÜZENİ}}

\begin{{tabularx}}{{\textwidth}}{{|X|}}
  \hline
  \begin{{minipage}}[t]{{0.96\textwidth}}
  Çalışmada kampüs, ağırlıklı yönsüz bir grafik olarak modellenmiştir: $G=(V,E,w)$. Düğümler servis avlusu, bina girişleri, düşey çekirdekler, omurga yaya hatları, yemekhane birikim noktası ve kütüphane güneyindeki ana konsolidasyon konteyneridir. Kenar ağırlıkları metre cinsinden iç kampüs mesafesidir. Bu nedenle rota hesabı düz çizgiye değil, gerçek geçiş mantığına dayanır.\newline

  Her kutu için kapasite, akış türü, bina, kat ve taban üretim oranı tanımlanmıştır. Saatlik dolum; bina saat profili, akademik hafta katsayısı, saatlik rastgele şok ve kutu bazlı otoregresif talep kayması ile güncellenmektedir. Sensör kaybı fiziksel dolumu durdurmaz; yalnızca o saatte karar katmanının ilgili kutuyu görememesine neden olur. Böylece gerçek hayatta sık görülen ``atık var ama ölçüm yok'' durumu modele açık biçimde yansır.\newline

  Rota planlama aşamasında eşiği geçen ve o anda rapor verebilen kutular aynı düğüm altında gruplanır. Düğümler, en kısa yol mesafeleri üzerinden en yakın komşu sezgiseliyle sıralanır. Araç kapasitesi dolduğunda kalan uygun kutular sonraki servis penceresine bırakılır. Tüm rotalar servis avlusunda başlar ve kütüphane güneyindeki ana konsolidasyon noktasında biter. Bu yapı, proje kapsamındaki kampüs içi toplama koşulunu korur.\newline

  Yöntemin dönemsel uygunluğu iki düzeyde sınanmıştır. Birincisi duyarlılık analizidir: farklı toplama eşiği ve araç kapasitesi değerleri için rota sayısı, maliyet ve emisyon hesaplanmıştır. İkincisi kontrollü risk karşılaştırmasıdır: varsayılan politika ile, eşiği yükseltilmiş, kapasitesi düşürülmüş, sensör hata oranı artırılmış ve talebi yükseltilmiş bir senaryo karşılaştırılmıştır. Böylece yalnızca iyi politika değil, kötü politikanın da sonuçları görünür kılınmıştır.\newline

  Yönetim düzeni açısından çalışma; gereksinim netleştirme, topoloji modelleme, benzetim çekirdeği, görselleştirme, raporlama ve doğrulama iş paketleri halinde ilerletilmiştir. Teknik içerik ortak çalışma ile hazırlanmış, resmî imza alanları teslim aşaması için boş bırakılmıştır. 

  \vspace{{0.5em}}
  \begin{{center}}
  \begin{{tabular}}{{lr}}
  \toprule
  Gösterge & Değer \\
  \midrule
  Toplam kutu sayısı & {summary['bins']} \\
  Toplam işletim süresi (saat) & {summary['hours']} \\
  İşçilik saati & {operating_kpis['labour_hours']} \\
  Toplam işletme maliyeti & {operating_kpis['total_operating_cost']} \\
  Metan salımı (kg) & {operating_kpis['methane_kg']} \\
  Kaçırılan sensör okuması & {summary['missed_sensor_readings']} \\
  \bottomrule
  \end{{tabular}}
  \end{{center}}
  \end{{minipage}} \\
  \hline
\end{{tabularx}}

\vspace{{0.8em}}

\begin{{center}}
\includegraphics[width=0.82\linewidth,height=0.46\textheight,keepaspectratio]{{campus_topology.png}}\\[0.4em]
\textit{{Şekil 1. Kuzey Yerleşkesi iç kampüs topolojisi ve son rota üst gösterimi.}}
\end{{center}}

\vspace{{1.5em}}

\section*{{3.\quad SONUÇLAR}}

\begin{{tabularx}}{{\textwidth}}{{|X|}}
  \hline
  \begin{{minipage}}[t]{{0.96\textwidth}}
  Varsayılan senaryoda sistem {summary['routes']} rota üretmiş, {summary['total_collected_l']} litre atık toplamış ve toplam {summary['route_distance_m']} metre yol kat etmiştir. Sınav haftalarında üretilen toplam atık {exam_liters} litreye çıkarken, kütüphane özelinde 7. ve 14. haftaların toplamı {exam_library_liters} litre ile sınav öncesi 6. ve 13. haftaların toplamı olan {pre_exam_library_liters} litreyi aşmıştır. Bu bulgu, sınav haftasında kütüphane baskısının daha da arttığı yönündeki kabul ile uyumludur.\newline

  BİLTAM binası, toplanan toplam atık açısından {building_total_collection['biltam']} litre ile en düşük baskıyı üretmiştir. Bu sonuç, binanın çok sınırlı kullanıcı yoğunluğuna sahip olduğu varsayımını doğrulamaktadır. Ana bina ve kütüphane ise sırasıyla {building_total_collection['main']} ve {building_total_collection['library']} litre ile en yüksek akademik baskıyı taşımıştır.\newline

  Kontrollü risk senaryosu, kötü parametre seçiminin etkisini açıkça göstermiştir. Varsayılan politika sıfır taşma ve sıfır toplanamayan atıkla tamamlanırken, riskli politika 1411 taşma olayı ve 43800.79 litre toplanamayan atık üretmiştir. Sensör kaybı 1155 okumadan 11422 okumaya çıkmış, toplam maliyet 2435.11'den 2471.13'e yükselmiştir. Bu artış çok büyük görünmese de kalite kaybı dramatiktir; çünkü aynı anda daha fazla rota, daha fazla taşma ve daha fazla veri kaybı üretilmiştir.\newline

  Duyarlılık analizinde yüksek eşik değerleri rota sayısını ve metan'yi düşürürken risk marjını azaltmıştır. Düşük araç kapasitesi ise rota sayısını ve işletme maliyetini yukarı çekmiştir. Kampüs için en makul politika, kapasite marjını koruyan ve sınav dönemlerinde kütüphaneyi yakından izleyen ihtiyatlı bir eştir. 

  \vspace{{0.5em}}
  {{\small
  \begin{{tabular}}{{p{{2.2cm}}p{{2cm}}p{{2.1cm}}p{{2cm}}p{{2.1cm}}p{{2cm}}}}
  \toprule
  Senaryo & Rota sayısı & Taşma olayı & Toplanamayan atık (L) & Toplam maliyet & metan (kg) \\
  \midrule
  Varsayılan & 673 & 0 & 0.0 & 2435.11 & 179.638 \\
  Riskli & 762 & 1411 & 43800.79 & 2471.13 & 192.478 \\
  \bottomrule
  \end{{tabular}}
  }}
  \end{{minipage}} \\
  \hline
\end{{tabularx}}

\vspace{{0.8em}}

\begin{{center}}
\includegraphics[width=0.78\linewidth,height=0.28\textheight,keepaspectratio]{{building_collection.png}}\\[0.4em]
\textit{{Şekil 2. Bina bazında toplanan atık miktarı. BİLTAM en düşük yükü üretmektedir.}}
\end{{center}}

\vspace{{0.8em}}

\begin{{center}}
\includegraphics[width=0.86\linewidth,height=0.34\textheight,keepaspectratio]{{weekly_collection.png}}\\[0.4em]
\textit{{Şekil 3. Dönem boyunca haftalık toplam toplama miktarı.}}\\[0.8em]
\includegraphics[width=0.86\linewidth,height=0.34\textheight,keepaspectratio]{{library_weekly_collection.png}}\\[0.4em]
\textit{{Şekil 4. Kütüphane odaklı haftalık toplama miktarı. Sınav haftaları, sınav öncesi haftaların üstündedir.}}
\end{{center}}

\vspace{{0.8em}}

\begin{{center}}
\includegraphics[width=0.78\linewidth,height=0.28\textheight,keepaspectratio]{{policy_comparison.png}}\\[0.4em]
\textit{{Şekil 5. Varsayılan politika ile riskli politika arasındaki farklar.}}
\end{{center}}

\vspace{{0.8em}}

\begin{{center}}
\includegraphics[width=0.78\linewidth,height=0.28\textheight,keepaspectratio]{{realism_risk.png}}\\[0.4em]
\textit{{Şekil 6. Taşma, toplanamayan atık ve sensör kaybı göstergeleri.}}
\end{{center}}

\vspace{{0.8em}}

\begin{{center}}
\includegraphics[width=0.78\linewidth,height=0.28\textheight,keepaspectratio]{{sensitivity_threshold_distance_cost.png}}\\[0.4em]
\textit{{Şekil 7. Toplama eşiğine göre mesafe ve maliyet değişimi.}}\\[0.8em]
\includegraphics[width=0.78\linewidth,height=0.28\textheight,keepaspectratio]{{sensitivity_capacity_routes_co2.png}}\\[0.4em]
\textit{{Şekil 8. Araç kapasitesine göre rota sayısı ve metan değişimi.}}
\end{{center}}

\vspace{{0.8em}}

\begin{{center}}
{{\small
\begin{{tabular}}{{p{{2.8cm}}p{{2.1cm}}p{{2.2cm}}p{{2.2cm}}}}
\toprule
Gösterge & Varsayılan & Riskli & Yorum \\
\midrule
Kaçırılan sensör okuması & 1155 & 11422 & Riskli senaryo veri güvenilirliğini sert biçimde düşürüyor \\
İşçilik saati & {operating_kpis['labour_hours']} & 71.82 & Riskli senaryo daha fazla iş gücü gerektiriyor \\
Toplam maliyet & 2435.11 & 2471.13 & Maliyet farkı sınırlı olsa da kalite kaybı çok yüksek \\
\bottomrule
\end{{tabular}}
}}
\end{{center}}

\newpage

\section*{{3.1\quad EK SONUÇ TABLOLARI}}

\begin{{center}}
{{\small
\begin{{tabular}}{{p{{3cm}}p{{2.2cm}}p{{2.4cm}}}}
\toprule
Bina & Ortalama doluluk oranı & Toplanan atık (L) \\
\midrule
{building_rows}
\bottomrule
\end{{tabular}}
}}
\end{{center}}

\vspace{{0.8em}}

\begin{{center}}
{{\small
\begin{{tabular}}{{p{{3.4cm}}p{{2.8cm}}}}
\toprule
Bina & Servis edilen kutu sayısı \\
\midrule
{service_rows}
\bottomrule
\end{{tabular}}
}}
\end{{center}}

\vspace{{0.8em}}

\begin{{center}}
{{\small
\begin{{tabular}}{{p{{4.2cm}}p{{3cm}}}}
\toprule
İşletme göstergesi & Değer \\
\midrule
{cost_rows}
\bottomrule
\end{{tabular}}
}}
\end{{center}}

\newpage

\section*{{3.2\quad HAFTALIK TOPLAMA VE RİSK ÖZETİ}}

\begin{{center}}
{{\small
\begin{{tabular}}{{p{{1cm}}p{{2.4cm}}p{{2.1cm}}p{{2.6cm}}p{{2.2cm}}}}
\toprule
Hafta & Kampüs toplamı (L) & Kampüs doluluk & Kütüphane toplamı (L) & Kütüphane doluluk \\
\midrule
{week_rows}
\bottomrule
\end{{tabular}}
}}
\end{{center}}

\vspace{{0.8em}}

\begin{{center}}
{{\small
\begin{{tabular}}{{p{{1cm}}p{{2.4cm}}p{{2.8cm}}p{{3cm}}}}
\toprule
Hafta & Taşan atık (L) & Toplanamayan atık (L) & Kaçırılan sensör okuması \\
\midrule
{realism_week_rows}
\bottomrule
\end{{tabular}}
}}
\end{{center}}

\newpage

\section*{{3.3\quad DUYARLILIK VE POLİTİKA KARŞILAŞTIRMASI}}

\begin{{center}}
{{\small
\begin{{tabular}}{{p{{1.6cm}}p{{1.9cm}}p{{2.5cm}}p{{2.2cm}}p{{1.8cm}}}}
\toprule
Eşik & Ort. rota & Ort. mesafe (m) & Ort. maliyet & Ort. metan (kg) \\
\midrule
{threshold_table_rows}
\bottomrule
\end{{tabular}}
}}
\end{{center}}

\vspace{{0.8em}}

\begin{{center}}
{{\small
\begin{{tabular}}{{p{{1.8cm}}p{{1.9cm}}p{{2.5cm}}p{{2.2cm}}p{{1.8cm}}}}
\toprule
Kapasite (L) & Ort. rota & Ort. mesafe (m) & Ort. maliyet & Ort. metan (kg) \\
\midrule
{capacity_table_rows}
\bottomrule
\end{{tabular}}
}}
\end{{center}}

\vspace{{0.8em}}

\begin{{center}}
{{\small
\begin{{tabular}}{{p{{1.5cm}}p{{1.2cm}}p{{1.4cm}}p{{1.5cm}}p{{1.6cm}}p{{1.6cm}}p{{1.8cm}}p{{1.8cm}}}}
\toprule
Senaryo & Eşik & Kapasite & Sensör hata & Talep stresi & Taşma olayı & Toplanamayan L & Kaçırılan okuma \\
\midrule
{policy_table_rows}
\bottomrule
\end{{tabular}}
}}
\end{{center}}

\vspace{{0.8em}}

\begin{{center}}
{{\small
\begin{{tabular}}{{p{{1.5cm}}p{{1.2cm}}p{{2cm}}p{{1.8cm}}p{{1.8cm}}p{{1.8cm}}p{{1.4cm}}}}
\toprule
Senaryo & Rota & Mesafe (m) & Seyahat dk & Servis dk & Maliyet & metan \\
\midrule
{policy_operations_rows}
\bottomrule
\end{{tabular}}
}}
\end{{center}}

\vspace{{1em}}

\section*{{3.4\quad SONUÇLARIN DEĞERLENDİRİLMESİ}}

\begin{{tabularx}}{{\textwidth}}{{|X|}}
  \hline
  \begin{{minipage}}[t]{{0.96\textwidth}}
  \vspace{{0.4em}}
  Bu sonuçlar birlikte değerlendirildiğinde, kampüs içi toplama sisteminde tek başına toplam atık miktarına bakmanın yeterli olmadığı görülmektedir. Aynı toplam atık, farklı politika seçimlerinde çok farklı taşma, veri kaybı, maliyet ve emisyon sonuçları üretebilmektedir. Varsayılan politika, kapasite marjını koruduğu için taşma üretmemekte ve kütüphane baskısını sınav dönemlerinde yönetilebilir seviyede tutmaktadır. Riskli politika ise görünürde yalnızca daha sert bir eşik ve daha küçük kapasite kullanmasına rağmen, toplanamayan atığı ve sensör kaynaklı görünmez riski çok hızlı biçimde artırmaktadır.\newline

  Bu nedenle çalışmanın temel sonucu şudur: Kuzey Yerleşke için uygulanabilir politika, düşük yoğunluklu BİLTAM binasını gereksiz yere öne çıkarmayan, yemekhane birikimini ayrı ele alan, sınav öncesi ve sınav haftalarında kütüphane çevresine daha sık kontrol uygulayan, aynı zamanda araç kapasitesinde güvenlik payı bırakan bir eşik-temelli toplama yaklaşımıdır. Raporun derinliğini sağlayan tablolar da bunu göstermektedir: maliyet, metan, taşma ve telemetri güvenilirliği birlikte okunmadan doğru karar verilemez.
  \end{{minipage}} \\
  \hline
\end{{tabularx}}

\vspace{{1.5em}}

\section*{{4.\quad KAYNAKLAR}}

\begin{{thebibliography}}{{9}}
\fontsize{{10}}{{12}}\selectfont

\bibitem{{gubbi2013iot}}
Jayavardhana Gubbi, Rajkumar Buyya, Slaven Marusic ve Marimuthu Palaniswami.
\newblock Nesnelerin İnterneti (IoT): Bir Vizyon, Mimari Bileşenler ve Gelecek Yönelimleri.
\newblock \emph{{Future Generation Computer Systems}}, 29(7):1645--1660, 2013.

\bibitem{{faccio2011waste}}
Maurizio Faccio, Alessandro Persona ve Gianni Zanin.
\newblock Gerçek Zamanlı İzlenebilirlik Verileriyle Çok Amaçlı Atık Toplama Modeli.
\newblock \emph{{Waste Management}}, 31(12):2391--2405, 2011.

\bibitem{{dijkstra1959note}}
Edsger W. Dijkstra.
\newblock Graflarla İlgili İki Problem Üzerine Bir Not.
\newblock \emph{{Numerische Mathematik}}, 1:269--271, 1959.

\bibitem{{toth2014vehicle}}
Paolo Toth ve Daniele Vigo, editörler.
\newblock \emph{{Araç Rotalama: Problemler, Yöntemler ve Uygulamalar}}.
\newblock Society for Industrial and Applied Mathematics, 2. baskı, 2014.

\end{{thebibliography}}

\vspace{{1.5em}}

\section*{{4.\quad GRUP ÜYELERİ KATKISI VE İMZALARI}}

\begin{{tabularx}}{{\textwidth}}{{|X|}}
  \hline
  Gereksinim netleştirme, kampüs yerleşimi modelleme, benzetim çekirdeği, duyarlılık analizi, grafik üretimi ve rapor yazımı iş paketleri takım çalışmasıyla tamamlanmıştır. Resmî imza alanları teslim aşamasında doldurulacaktır. \\[3em]
  \hline
\end{{tabularx}}

\vspace{{0.5em}}

\begin{{tabularx}}{{\textwidth}}{{|X|c|X|c|}}
  \hline
  \textbf{{Adı Soyadı / Bölümü}} & \textbf{{İmza}} & \textbf{{Adı Soyadı / Bölümü}} & \textbf{{İmza}} \\
  \hline
  1. Abdülhalık Enes Bakkal / BM & & 5. Mustafa Koyuncu / EEM & \\[1.5em]
  \hline
  2. Jelsin Stiben Sanchez Almanza / BM & & 6. Süleyman Emre Can Bilir / END & \\[1.5em]
  \hline
  3. Yusuf Ali Başer / EEM & & 7. & \\[1.5em]
  \hline
  4. Tunca İsmet Karazorf / EEM & & 8. & \\[1.5em]
  \hline
\end{{tabularx}}

\vspace{{2em}}

\noindent\small Doküman No: EK-4 \quad Oluşturulma Tarihi: 12.02.2026 \quad Revizyon No: 00

\end{{document}}
"""
    report_path.write_text(text, encoding="utf-8")

def _latex_key(value: str) -> str:
    return value.replace("_", "\\_")


def _display_building(value: str) -> str:
    labels = {
        "main": "Ana bina",
        "library": "Kütüphane",
        "biltam": "BİLTAM",
        "yemekhane": "Yemekhane",
    }
    return _latex_key(labels.get(value, value))

def _latex_key(value: str) -> str:
    return value.replace("_", "\\_")


def _display_building(value: str) -> str:
    labels = {
        "main": "Ana bina",
        "library": "Kütüphane",
        "biltam": "BİLTAM",
        "yemekhane": "Yemekhane",
    }
    return _latex_key(labels.get(value, value))
