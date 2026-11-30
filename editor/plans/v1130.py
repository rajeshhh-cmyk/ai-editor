"""Plan: 1130 – Normal vs Low semen analysis report (Hindi)."""
RAW = "raw/1130.mp4"
DB = "work/r1130_db.npy"

CAPTION_Y = 1640  # keep captions clear of her mouth/chin in the pushed-down split framing

B, R = "black", "red"

# First ~5 s: background behind Ma'am split green | red at 60% with hook labels (normal vs low report)
HOOK_SPLIT_BG = {"t1": 5.0, "fade": 0.4, "opacity": 0.6, "left": [34, 170, 70], "right": [222, 34, 44],
                 "labels": ["NORMAL REPORT", "LOW COUNT"], "marks": ["✓", "✗"],
                 "cards": ["reports/card_normal.png", "reports/card_low.png"]}  # user-supplied reports (PII blurred)

# Top band: Mixkit stock (free licence, no attribution) + local AI illustrations + Matoshree reception for CTA
BROLL = {
    "normal": [("reports/band_normal.png", 0, 0.5, 0), ("mixkit/mk_23618.mp4", 2.0, 0.45, 0), ("ai/sperm_egg_2.png", 0, 0.5, 0)],
    "low": [("reports/band_low.png", 0, 0.5, 0), ("mixkit/mk_8751.mp4", 3.0, 0.45, 0), ("mixkit/mk_25585.mp4", 2.0, 0.40, 0)],
    "causes": [("mixkit/mk_36446.mp4", 4.0, 0.40, 0), ("mixkit/mk_22735.mp4", 1.0, 0.50, 0),
               ("mixkit/mk_25251.mp4", 3.0, 0.40, 0)],
    "fix": [("mixkit/mk_4624.mp4", 2.0, 0.45, 0), ("ai/icsi_2.png", 0, 0.5, 0), ("mixkit/mk_46749.mp4", 3.0, 0.45, 0)],
    "father": [("mixkit/mk_12913.mp4", 0.5, 0.40, 0), ("mixkit/mk_14391.mp4", 4.0, 0.50, 0)],
    "cta": [("src/VID-20240604-WA0135.mp4", 2.0, 0.45, 0), ("src/IMG_20240404_175017.jpg", 0.0, 0.40, 0)],
}
SPLIT_FRAC = {"hook": 0.0, "cta": 1.0}  # hook: full frame (split background effect); others ~60% split

SECTIONS = [
    {"name": "hook", "zoom": "wide", "card_y": 150,
     "card": {"lines": [[["Normal", B], ["vs", B], ["Low", R], ["Sperm", R], ["Count", R]],
                        [["Report", B], ["में", B], ["फर्क", B], ["क्या", B], ["है?", B]]], "size": 64},
     "ranges": [[0.0, 2.45], [2.75, 7.75]],
     "caps": [("ये एक normal semen", 0.0), ("analysis की report है,", 1.40), ("while ये एक semen analysis", 2.80),
              ("की report जिसमें", 4.76), ("count कम है", 5.76), ("और motility भी कम है।", 6.46)]},
    {"name": "normal",
     "card": {"lines": [[["Normal", B], ["Report", B], ["=", B]], [["Natural", R], ["Pregnancy", R], ["आसान", B]]],
              "size": 64},
     "ranges": [[8.15, 19.12]],
     "caps": [("Normal semen analysis के साथ", 8.20), ("natural pregnancy होने में", 10.14), ("आसानी होती है,", 11.80),
              ("क्योंकि लाखों sperms", 13.18), ("egg के पास present होते हैं", 15.00), ("और fertilization करने में", 16.78),
              ("help करते हैं।", 18.34)]},
    {"name": "low",
     "card": {"lines": [[["Low", R], ["Count", R], ["+", B], ["Low", R], ["Motility", R]],
                        [["=", B], ["Pregnancy", B], ["में", B], ["देरी", B]]], "size": 64},
     "ranges": [[19.22, 30.28]],
     "caps": [("Low semen report के साथ", 19.26), ("और अगर movement में", 20.88), ("दिक्कत है sperms के,", 22.24),
              ("तो बहुत सारे sperms", 23.42), ("egg के पास पहुँच नहीं पाते", 25.04), ("और natural pregnancy", 26.80),
              ("conceive होने में", 28.10), ("वक्त लग सकता है।", 29.22)]},
    {"name": "causes",
     "card": {"lines": [[["Low", B], ["Sperm", B], ["Count", B], ["के", B], ["कारण", B]],
                        [["Smoking,", R], ["Alcohol,", R], ["Stress", R]]], "size": 64},
     "ranges": [[36.45, 44.62], [49.85, 55.55]],
     "caps": [("बहुत बार ऐसा देखा गया है", 36.50), ("कि जिनमें low semen count", 37.94), ("की report होती है,", 39.40),
              ("उनमें कुछ आदतें जैसे", 40.50), ("addiction history,", 42.56), ("smoking, alcohol।", 43.62),
              ("बहुत बार husband की", 49.90), ("कोई addiction history", 51.10), ("या फिर stress", 52.10),
              ("इन सब से associated होती है।", 53.70)]},
    {"name": "fix",
     "card": {"lines": [[["Lifestyle", R], ["बदलें", B], ["+", B], ["ICSI", R]],
                        [["=", B], ["Pregnancy", B], ["Possible", R]]], "size": 64},
     "ranges": [[57.22, 59.26], [60.04, 68.25], [68.98, 76.42]],
     "caps": [("Low sperm count वाले husbands", 57.28), ("अपनी lifestyle modification करके,", 60.10),
              ("smoking, alcohol", 62.66), ("इन सब को छोड़ करके,", 63.74), ("अपने sperm की quality को", 65.18),
              ("improve कर सकते हैं।", 67.02), ("और अगर ज़रूरत है,", 69.02), ("तो ICSI की मदद से", 70.74),
              ("एक अच्छे sperm को", 72.10), ("egg के अंदर डाल कर", 73.46), ("pregnancy possible होती है।", 74.70)]},
    {"name": "father",
     "card": {"lines": [[["Low", R], ["Count", R], ["का", B], ["मतलब", B], ["ये", B], ["नहीं", B]],
                        [["कि", B], ["आप", B], ["पिता", R], ["नहीं", B], ["बन", B], ["सकते", B]]], "size": 62},
     "ranges": [[77.20, 81.72], [88.55, 91.28]],
     "caps": [("Low sperm count report का", 77.24), ("मतलब ये नहीं है", 78.72), ("कि आप पिता नहीं बन सकते,", 79.66),
              ("पर सही समय पे", 88.62), ("सही treatment ज़रूरी है।", 89.84)]},
    {"name": "cta", "card": None,
     "ranges": [[91.90, 98.40]],
     "caps": [("Sperm count कैसे बढ़ाना है", 91.95), ("यदि आपको इसकी जानकारी चाहिए,", 93.38), ("तो हमें follow कीजिए", 95.86),
              ("और comment कीजिए \"GUIDE\"", 97.04)]},
]
END_TAIL = [55.50, 57.70]  # silent sitting stretch reused under the end card
