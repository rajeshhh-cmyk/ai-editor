"""Generate AI B-roll stills (SDXL-Turbo, CPU) for the top band. Usage: gen_ai_broll.py [name ...]"""
import os, sys, time, torch
from diffusers import AutoPipelineForText2Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "broll/ai")
os.makedirs(OUT, exist_ok=True)

STYLE = ("photorealistic, candid documentary photo, soft natural window light, clean modern Indian private hospital, "
         "warm gentle colours, shallow depth of field, 35mm lens, high detail")
SCENES = {
    "hook_a": "young Indian mother resting in a hospital bed after a caesarean delivery, holding her newborn baby wrapped "
              "in a white blanket, smiling Indian nurse in blue scrubs beside the bed, IV stand",
    "m1_a": "Indian nurse in blue scrubs supporting a young Indian new mother in a hospital gown as she walks slowly "
            "down a bright hospital corridor, holding her arm",
    "m1_b": "young Indian new mother in a hospital gown taking slow careful steps beside her hospital bed, holding the "
            "bed rail, nurse watching, recovery room",
    "m2_a": "young Indian new mother sitting up in a hospital bed drinking water from a glass, bowl of soup and a green "
            "coconut with straw on the bedside table",
    "m2_b": "close-up of a green tender coconut with a straw, a glass of water and a bowl of vegetable soup on a hospital "
            "bedside table, new mother blurred in background",
    "m3_a": "healthy Indian meal on a hospital tray: yellow dal, two rotis, green vegetable sabzi, fresh fruit bowl and "
            "salad, top-down view, steel bowls",
    "m3_b": "young Indian new mother in a hospital bed eating a balanced meal of roti, dal, vegetables and fruits from a "
            "tray, smiling",
    "m4_a": "Indian lady doctor in white coat explaining a medicine prescription to a young Indian new mother holding her "
            "newborn baby in a hospital room, tablets on the table",
    "m4_b": "young Indian mother breastfeeding her newborn baby in a hospital bed, covered with a soft shawl, peaceful, "
            "modest, medicine strips on bedside table",
}
SCENES.update({
    "sperm_egg": "scientific 3D medical illustration of many healthy sperm cells swimming toward a large glowing human egg cell, "
                 "microscopic view, soft blue and pink light, clean, educational",
    "sperm_few": "scientific 3D medical illustration of only a few slow sperm cells far away from a large human egg cell, "
                 "empty space, microscopic view, muted blue tones, educational",
    "icsi": "ICSI procedure under microscope, fine glass micro-needle injecting a single sperm into a human egg cell held by a "
            "pipette, laboratory microscopy image, blue tint, educational",
})
SCENES.update({
    "belly": "42 year old Indian housewife in a saree, slim arms but a protruding belly, measuring her waist with a tape "
             "measure at home, worried expression",
    "knee": "middle-aged Indian woman holding her painful knee while climbing stairs at home, wincing, warm light",
    "breathless": "tired middle-aged Indian woman out of breath resting on a staircase railing, hand on chest",
    "drowsy": "middle-aged Indian woman feeling very sleepy in the afternoon, yawning on a sofa at home",
    "fasting": "Indian woman sitting at dining table with an empty plate, skipping lunch to lose weight, sad",
    "ayurveda": "ayurvedic herbs and powders in brass bowls on a wooden table, triphala, guggul, turmeric, leaves, "
                "soft daylight, top view",
    "vaidya": "Indian lady ayurvedic doctor in a clinic checking the pulse of a middle-aged woman patient, herbs on desk",
})
SCENES.update({
    "waist": "close-up of a yellow measuring tape around the waist of an Indian woman in a saree, tape shows 38 inches, "
             "slim arms visible, at home, soft light",
    "kneepain": "middle-aged Indian woman sitting on a sofa holding her painful knee with both hands, wincing, home "
                "interior, soft daylight",
    "snoring": "middle-aged Indian woman asleep in bed at night with mouth open snoring, dim bedside lamp, bedroom",
    "hungry": "middle-aged Indian woman sitting at a dining table with an empty steel plate in front of her, pushing the "
              "plate away, skipping lunch, sad face",
    "nap": "middle-aged Indian woman in a saree sleeping on a sofa in the afternoon after lunch, sunlight through curtains",
    "bp": "Indian doctor checking blood pressure of a middle-aged Indian woman with a BP cuff on her arm, clinic",
    "sugar": "close-up of a glucometer blood sugar test on the finger of an Indian woman, clinic table",
    "kadha": "Indian woman holding a cup of warm ayurvedic herbal kadha decoction, steam rising, kitchen, morning light",
    "yogahome": "middle-aged Indian woman doing yoga on a mat in her living room, calm, morning light",
    "clinic": "modern ayurveda clinic consultation room, Indian lady doctor in a white coat talking with a middle-aged "
              "Indian woman patient across a desk, herbs jars on shelf",
})
NEG = "text, watermark, logo, letters, deformed hands, extra fingers, distorted face, cartoon, blurry, nsfw"


def main(names):
    torch.set_num_threads(os.cpu_count())
    pipe = AutoPipelineForText2Image.from_pretrained("stabilityai/sdxl-turbo", torch_dtype=torch.bfloat16,
                                                     variant="fp16")
    pipe.set_progress_bar_config(disable=True)
    for n in names:
        for seed in (1, 2):
            path = f"{OUT}/{n}_{seed}.png"
            if os.path.exists(path):
                continue
            t = time.time()
            g = torch.Generator().manual_seed(seed * 1000 + hash(n) % 997)
            im = pipe(prompt=f"{SCENES[n]}, {STYLE}", negative_prompt=NEG, num_inference_steps=4,
                      guidance_scale=0.0, width=1024, height=576, generator=g).images[0]
            im.save(path)
            print(f"{n}_{seed} {time.time() - t:.0f}s", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:] or list(SCENES))
