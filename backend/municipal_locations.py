from __future__ import annotations

from typing import Dict, List


MUNICIPAL_LOCATIONS: List[Dict[str, object]] = [
    # Corporations
    {"name": "Thiruvananthapuram Corporation", "lat": 8.5241, "lng": 76.9366, "type": "Corporation"},
    {"name": "Kochi Corporation", "lat": 9.9312, "lng": 76.2673, "type": "Corporation"},
    {"name": "Kozhikode Corporation", "lat": 11.2588, "lng": 75.7804, "type": "Corporation"},
    {"name": "Kollam Corporation", "lat": 8.8932, "lng": 76.6141, "type": "Corporation"},
    {"name": "Thrissur Corporation", "lat": 10.5276, "lng": 76.2144, "type": "Corporation"},
    {"name": "Kannur Corporation", "lat": 11.8745, "lng": 75.3704, "type": "Corporation"},

    # Municipalities (Approximate centers for key locations across districts)
    # Thiruvananthapuram District
    {"name": "Neyyattinkara Municipality", "lat": 8.4000, "lng": 77.0833, "type": "Municipality"},
    {"name": "Nedumangad Municipality", "lat": 8.6044, "lng": 77.0019, "type": "Municipality"},
    {"name": "Attingal Municipality", "lat": 8.6961, "lng": 76.8143, "type": "Municipality"},
    {"name": "Varkala Municipality", "lat": 8.7379, "lng": 76.7163, "type": "Municipality"},
    
    # Kollam District
    {"name": "Paravur Municipality", "lat": 8.8144, "lng": 76.6713, "type": "Municipality"},
    {"name": "Punalur Municipality", "lat": 9.0100, "lng": 76.9300, "type": "Municipality"},
    {"name": "Karunagappally Municipality", "lat": 9.0600, "lng": 76.5300, "type": "Municipality"},
    {"name": "Kottarakkara Municipality", "lat": 9.0000, "lng": 76.7700, "type": "Municipality"},

    # Pathanamthitta District
    {"name": "Pathanamthitta Municipality", "lat": 9.2667, "lng": 76.7833, "type": "Municipality"},
    {"name": "Thiruvalla Municipality", "lat": 9.3800, "lng": 76.5800, "type": "Municipality"},
    {"name": "Adoor Municipality", "lat": 9.1600, "lng": 76.7300, "type": "Municipality"},
    {"name": "Pandalam Municipality", "lat": 9.2300, "lng": 76.6800, "type": "Municipality"},

    # Alappuzha District
    {"name": "Alappuzha Municipality", "lat": 9.4981, "lng": 76.3388, "type": "Municipality"},
    {"name": "Cherthala Municipality", "lat": 9.6900, "lng": 76.3400, "type": "Municipality"},
    {"name": "Kayamkulam Municipality", "lat": 9.1700, "lng": 76.5000, "type": "Municipality"},
    {"name": "Mavelikkara Municipality", "lat": 9.2400, "lng": 76.5500, "type": "Municipality"},
    {"name": "Chengannur Municipality", "lat": 9.3200, "lng": 76.6100, "type": "Municipality"},
    {"name": "Haripad Municipality", "lat": 9.2800, "lng": 76.4600, "type": "Municipality"},

    # Kottayam District
    {"name": "Kottayam Municipality", "lat": 9.5916, "lng": 76.5222, "type": "Municipality", "logo": "https://upload.wikimedia.org/wikipedia/commons/5/5b/Govt_of_Kerala_Logo.png"},
    {"name": "Changanassery Municipality", "lat": 9.4500, "lng": 76.5500, "type": "Municipality", "logo": "https://upload.wikimedia.org/wikipedia/commons/5/5b/Govt_of_Kerala_Logo.png"},
    {"name": "Pala Municipality", "lat": 9.7100, "lng": 76.6800, "type": "Municipality", "logo": "https://upload.wikimedia.org/wikipedia/commons/5/5b/Govt_of_Kerala_Logo.png"},
    {"name": "Vaikom Municipality", "lat": 9.7500, "lng": 76.4000, "type": "Municipality", "logo": "https://upload.wikimedia.org/wikipedia/commons/5/5b/Govt_of_Kerala_Logo.png"},
    {"name": "Ettumanoor Municipality", "lat": 9.6700, "lng": 76.5600, "type": "Municipality", "logo": "https://upload.wikimedia.org/wikipedia/commons/5/5b/Govt_of_Kerala_Logo.png"},
    {"name": "Erattupetta Municipality", "lat": 9.6800, "lng": 76.7800, "type": "Municipality", "logo": "https://upload.wikimedia.org/wikipedia/commons/5/5b/Govt_of_Kerala_Logo.png"},

    # Idukki District
    {"name": "Thodupuzha Municipality", "lat": 9.8960, "lng": 76.7120, "type": "Municipality"},
    {"name": "Kattappana Municipality", "lat": 9.7500, "lng": 77.1000, "type": "Municipality"},

    # Ernakulam District
    {"name": "Aluva Municipality", "lat": 10.1076, "lng": 76.3516, "type": "Municipality"},
    {"name": "Kalamassery Municipality", "lat": 10.0500, "lng": 76.3100, "type": "Municipality"},
    {"name": "Thripunithura Municipality", "lat": 9.9500, "lng": 76.3500, "type": "Municipality"},
    {"name": "Thrikkakara Municipality", "lat": 10.0300, "lng": 76.3300, "type": "Municipality"},
    {"name": "North Paravur Municipality", "lat": 10.1500, "lng": 76.2300, "type": "Municipality"},
    {"name": "Perumbavoor Municipality", "lat": 10.1200, "lng": 76.4700, "type": "Municipality"},
    {"name": "Angamaly Municipality", "lat": 10.1900, "lng": 76.3900, "type": "Municipality"},
    {"name": "Muvattupuzha Municipality", "lat": 9.9800, "lng": 76.5800, "type": "Municipality"},
    {"name": "Kothamangalam Municipality", "lat": 10.0600, "lng": 76.6300, "type": "Municipality"},
    {"name": "Eloor Municipality", "lat": 10.0700, "lng": 76.2900, "type": "Municipality"},
    {"name": "Maradu Municipality", "lat": 9.9400, "lng": 76.3200, "type": "Municipality"},
    {"name": "Piravom Municipality", "lat": 9.8700, "lng": 76.5400, "type": "Municipality"},
    {"name": "Koothattukulam Municipality", "lat": 9.8500, "lng": 76.6000, "type": "Municipality"},

    # Thrissur District
    {"name": "Chalakudy Municipality", "lat": 10.3070, "lng": 76.3330, "type": "Municipality"},
    {"name": "Kodungallur Municipality", "lat": 10.2200, "lng": 76.2100, "type": "Municipality"},
    {"name": "Irinjalakuda Municipality", "lat": 10.3400, "lng": 76.2000, "type": "Municipality"},
    {"name": "Kunnamkulam Municipality", "lat": 10.6500, "lng": 76.0700, "type": "Municipality"},
    {"name": "Guruvayur Municipality", "lat": 10.5900, "lng": 76.0400, "type": "Municipality"},
    {"name": "Chavakkad Municipality", "lat": 10.5800, "lng": 76.0300, "type": "Municipality"},
    {"name": "Wadakkanchery Municipality", "lat": 10.6600, "lng": 76.2300, "type": "Municipality"},

    # Palakkad District
    {"name": "Palakkad Municipality", "lat": 10.7867, "lng": 76.6548, "type": "Municipality"},
    {"name": "Shoranur Municipality", "lat": 10.7600, "lng": 76.2700, "type": "Municipality"},
    {"name": "Ottappalam Municipality", "lat": 10.7700, "lng": 76.3700, "type": "Municipality"},
    {"name": "Chittur-Thathamangalam Municipality", "lat": 10.7000, "lng": 76.7200, "type": "Municipality"},
    {"name": "Mannarkkad Municipality", "lat": 10.9800, "lng": 76.4600, "type": "Municipality"},
    {"name": "Pattambi Municipality", "lat": 10.8100, "lng": 76.1900, "type": "Municipality"},
    {"name": "Cherpulassery Municipality", "lat": 10.8800, "lng": 76.3200, "type": "Municipality"},

    # Malappuram District
    {"name": "Malappuram Municipality", "lat": 11.0510, "lng": 76.0711, "type": "Municipality"},
    {"name": "Manjeri Municipality", "lat": 11.1200, "lng": 76.1200, "type": "Municipality"},
    {"name": "Perinthalmanna Municipality", "lat": 10.9700, "lng": 76.2200, "type": "Municipality"},
    {"name": "Ponnani Municipality", "lat": 10.7800, "lng": 75.9200, "type": "Municipality"},
    {"name": "Tirur Municipality", "lat": 10.9100, "lng": 75.9200, "type": "Municipality"},
    {"name": "Kottakkal Municipality", "lat": 11.0000, "lng": 76.0000, "type": "Municipality"},
    {"name": "Nilambur Municipality", "lat": 11.2700, "lng": 76.2300, "type": "Municipality"},
    {"name": "Kondotty Municipality", "lat": 11.1400, "lng": 75.9600, "type": "Municipality"},
    {"name": "Valanchery Municipality", "lat": 10.8800, "lng": 76.0600, "type": "Municipality"},
    {"name": "Tirurangadi Municipality", "lat": 11.0400, "lng": 75.9300, "type": "Municipality"},
    {"name": "Tanur Municipality", "lat": 10.9700, "lng": 75.8700, "type": "Municipality"},
    {"name": "Parappanangadi Municipality", "lat": 11.0500, "lng": 75.8600, "type": "Municipality"},

    # Kozhikode District
    {"name": "Vatakara Municipality", "lat": 11.6080, "lng": 75.5920, "type": "Municipality"},
    {"name": "Koyilandy Municipality", "lat": 11.4300, "lng": 75.7000, "type": "Municipality"},
    {"name": "Ramanattukara Municipality", "lat": 11.1800, "lng": 75.8700, "type": "Municipality"},
    {"name": "Feroke Municipality", "lat": 11.1900, "lng": 75.8400, "type": "Municipality"},
    {"name": "Payyoli Municipality", "lat": 11.5200, "lng": 75.6400, "type": "Municipality"},
    {"name": "Koduvally Municipality", "lat": 11.3500, "lng": 75.9000, "type": "Municipality"},
    {"name": "Mukkam Municipality", "lat": 11.3100, "lng": 75.9700, "type": "Municipality"},

    # Wayanad District
    {"name": "Kalpetta Municipality", "lat": 11.6100, "lng": 76.0830, "type": "Municipality"},
    {"name": "Sultan Bathery Municipality", "lat": 11.6600, "lng": 76.2600, "type": "Municipality"},
    {"name": "Mananthavady Municipality", "lat": 11.8000, "lng": 76.0000, "type": "Municipality"},

    # Kannur District
    {"name": "Thalassery Municipality", "lat": 11.7491, "lng": 75.4890, "type": "Municipality"},
    {"name": "Taliparamba Municipality", "lat": 12.0400, "lng": 75.3600, "type": "Municipality"},
    {"name": "Payyanur Municipality", "lat": 12.1000, "lng": 75.2000, "type": "Municipality"},
    {"name": "Koothuparamba Municipality", "lat": 11.8200, "lng": 75.5600, "type": "Municipality"},
    {"name": "Mattannur Municipality", "lat": 11.9300, "lng": 75.5700, "type": "Municipality"},
    {"name": "Iritty Municipality", "lat": 11.9800, "lng": 75.6700, "type": "Municipality"},
    {"name": "Anthoor Municipality", "lat": 11.9700, "lng": 75.3800, "type": "Municipality"},
    {"name": "Sreekandapuram Municipality", "lat": 12.0400, "lng": 75.5100, "type": "Municipality"},
    {"name": "Panoor Municipality", "lat": 11.7200, "lng": 75.6000, "type": "Municipality"},

    # Kasaragod District
    {"name": "Kasaragod Municipality", "lat": 12.5102, "lng": 74.9852, "type": "Municipality"},
    {"name": "Kanhangad Municipality", "lat": 12.3100, "lng": 75.0800, "type": "Municipality"},
    {"name": "Nileshwaram Municipality", "lat": 12.2500, "lng": 75.1200, "type": "Municipality"},
]
