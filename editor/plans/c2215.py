"""Plan: C2215 – Cesarean section के बाद ये 4 गलती."""
RAW = "raw/C2215.MP4"
DB = "work/raw_db.npy"
HOOK_SPLIT_BG = None
B, R = "black", "red"

# Top-band B-roll: Matoshree's own maternity-ward footage (Drive: "Matoshree Hospitals Data").
# (file in broll/src, start offset s, vertical focus 0..1)
BROLL = {  # (file under broll/, start s, vertical focus, corner trim to drop Gemini watermark)
    "hook": [("user/operation_room.png", 0, 0.5, 0.07), ("user/doctor_chart.png", 0, 0.5, 0.07)],   # user-supplied AI
    "m1": [("user/walk.mp4", 3.6, 0.45, 0.08)],                                                      # user-supplied AI video
    "m2": [("ai/m2_a_1.png", 0, 0.5, 0), ("ai/m2_b_2.png", 0, 0.5, 0)],
    "m3": [("user/diet.png", 0, 0.5, 0.07)],                                                          # user-supplied AI
    "m4": [("ai/m4_a_2.png", 0, 0.5, 0), ("ai/m4_b_2.png", 0, 0.5, 0)],
    "cta": [("src/VID-20240604-WA0135.mp4", 2.0, 0.45, 0), ("src/IMG_20240404_175017.jpg", 0.0, 0.40, 0)],
}
SPLIT_FRAC = {"hook": 1.0, "cta": 1.0}  # others: split ~60% of the section, then full-frame

SECTIONS = [
    {"name": "hook",
     "card": {"lines": [[["Cesarean", B], ["section", B], ["के", B], ["बाद", B]],
                        [["ये", R], ["4", R], ["गलतियाँ", R], ["बिल्कुल", R], ["न", R], ["करें!", R]]], "size": 70},
     "ranges": [[1.0, 6.75]],
     "caps": [("Cesarean section के बाद", 1.10), ("ये चार गलती", 2.44), ("आप बिल्कुल मत करना,", 3.14),
              ("नहीं तो lifetime", 4.18), ("problem हो सकती है।", 5.34)]},
    {"name": "m1",
     "card": {"lines": [[["पहली", B], ["गलती:", B]], [["Complete", R], ["Bed", R], ["Rest", R]]], "size": 64},
     "ranges": [[11.2, 13.3], [17.40, 20.95], [25.25, 29.40]],
     "caps": [("पहली गलती,", 11.30), ("complete bed rest।", 12.04),
              ("Cesarean section के बाद", 17.45), ("थोड़ा बहुत चलना", 19.12), ("ज़रूरी है।", 20.16),
              ("इससे blood circulation", 25.30), ("बना रहता है", 26.64), ("और constipation भी", 27.44),
              ("नहीं होता है।", 28.66)]},
    {"name": "m2",
     "card": {"lines": [[["दूसरी", B], ["गलती:", B]], [["पानी", R], ["कम", B], ["पीना", B]]], "size": 64},
     "ranges": [[50.95, 59.0], [62.85, 68.45]],
     "caps": [("दूसरी गलती,", 51.0), ("पानी कम पीना।", 51.76),
              ("आप Cesarean section के बाद", 52.72), ("थोड़ा थोड़ा पानी,", 54.52), ("नारियल पानी, soup", 55.62),
              ("ऐसी चीज़ें लेना", 56.88), ("शुरू कर सकते हैं।", 57.92),
              ("पेट साफ रहता है,", 62.90), ("urine infection भी", 64.38), ("कम होता है", 65.66),
              ("और दूध बनने में", 66.32), ("भी मदद मिलती है।", 67.50)]},
    {"name": "m3",
     "card": {"lines": [[["तीसरी", B], ["गलती:", B]], [["कम", R], ["खाना", R], ["या", B], ["सिर्फ", B],
                                                       ["दाल-चावल", R], ["खाना", B]]], "size": 64},
     "ranges": [[71.75, 75.25], [83.90, 94.65]],
     "caps": [("तीसरी गलती,", 71.80), ("कम खाना खाना", 72.50), ("या सिर्फ दाल-चावल खाना।", 73.56),
              ("Cesarean section के बाद", 83.95), ("आपको एक proper diet", 85.12), ("लेनी चाहिए।", 86.36),
              ("आपको उसमें fruits,", 87.45), ("vegetables, fiber", 89.08), ("ये सब include करने चाहिए।", 90.66),
              ("इससे recovery", 92.38), ("अच्छी होती है।", 93.68)]},
    {"name": "m4",
     "card": {"lines": [[["चौथी", B], ["गलती:", B]], [["अपने", B], ["मन", B], ["से", B], ["painkiller", R],
                                                      ["या", B], ["दवाई", R], ["लेना", B]]], "size": 64},
     "ranges": [[97.80, 109.25]],
     "caps": [("चौथी गलती,", 97.85), ("अपने मन से", 98.60), ("कोई भी painkiller", 99.46),
              ("या दवाई ले लेना।", 100.48), ("जो भी आप दवाइयाँ लेते हैं", 101.90), ("वो दूध के ज़रिए", 103.42),
              ("बच्चे तक पहुँचती है,", 104.34), ("इसलिए बिना doctor के पूछे", 105.60), ("कोई भी दवाई", 107.26),
              ("अपने मन से मत लीजिए।", 108.02)]},
    {"name": "cta", "card": None,
     "ranges": [[118.15, 122.9]],
     "caps": [("Cesarean section recovery की", 118.20), ("free guide चाहिए", 120.10), ("तो comment कीजिए", 121.08),
              ("\"C SECTION\"", 122.0)]},
]
END_TAIL = [122.95, 125.2]  # silent speaker footage under the end card
