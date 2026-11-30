"""Person masks with torchvision's DeepLabV3 (no remote code). mask(img: PIL RGB) -> float32 HxW in [0,1]."""
import numpy as np, torch
from PIL import Image, ImageFilter
from torchvision.models.segmentation import deeplabv3_resnet101, DeepLabV3_ResNet101_Weights

torch.set_num_threads(4)
_W = DeepLabV3_ResNet101_Weights.DEFAULT
_M = deeplabv3_resnet101(weights=_W).eval()
_PERSON = _W.meta["categories"].index("person")
_MEAN = torch.tensor([0.485, 0.456, 0.406])[:, None, None]
_STD = torch.tensor([0.229, 0.224, 0.225])[:, None, None]


def mask(img, work_h=896, feather=3):
    w, h = img.size
    sm = img.resize((int(w * work_h / h) // 8 * 8, work_h), Image.BILINEAR)
    x = (torch.from_numpy(np.asarray(sm)).permute(2, 0, 1).float() / 255 - _MEAN) / _STD
    with torch.no_grad():
        out = _M(x[None])["out"][0].softmax(0)[_PERSON].numpy()
    m = Image.fromarray((out * 255).astype("uint8")).resize((w, h), Image.BILINEAR)
    m = m.filter(ImageFilter.GaussianBlur(feather))
    return np.asarray(m).astype(np.float32) / 255
