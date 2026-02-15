import sys
import cv2
from insightface.app import FaceAnalysis
from insightface.model_zoo import get_model

def main(src_path, tgt_path, out_path):
    app = FaceAnalysis(name="buffalo_l", providers=["CPUExecutionProvider"])
    app.prepare(ctx_id=0, det_size=(640, 640))  # Higher resolution for better quality

    swapper = get_model("inswapper_128.onnx", download=True, providers=["CPUExecutionProvider"])

    src = cv2.imread(src_path)
    tgt = cv2.imread(tgt_path)

    src_faces = app.get(src)
    tgt_faces = app.get(tgt)

    if not src_faces:
        raise SystemExit("No face found in source")
    if not tgt_faces:
        raise SystemExit("No face found in target")

    src_face = max(src_faces, key=lambda f: (f.bbox[2] - f.bbox[0]) * (f.bbox[3] - f.bbox[1]))

    out = tgt.copy()
    for f in tgt_faces:
        out = swapper.get(out, f, src_face, paste_back=True)

    cv2.imwrite(out_path, out)

if __name__ == "__main__":
    # Hardcoded filenames for testing
    source_image = "s.png"
    target_image = "t.jpg"
    output_image = "output.jpg"
    
    main(source_image, target_image, output_image)
