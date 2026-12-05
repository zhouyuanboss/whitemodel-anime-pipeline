# 예제: 마네킹 둘, 주먹 한 방

[中文](README.md) · [English](README.en.md) · **한국어**

이 예제는 모델 없이 파이프라인의 앞부분을 끝까지 돌려 봅니다: 장면 만들기 → 미리보기 → 깊이 제어 영상 → 패키지 → 검사.
여기서 키프레임은 화이트 모델 미리보기를 임시로 쓴 것입니다. 실제 작업에서는 화이트 모델에서 그린 키프레임으로 바꾸세요 (docs/ko/02_키프레임.md 참고).

```bash
cd examples/mannequin_demo
blender -b --python build_scene.py -- out/demo.blend
blender -b out/demo.blend --python ../../whitemodel/preview_render.py -- out/preview 1-124
blender -b out/demo.blend --python ../../whitemodel/depth_render.py -- out/depth 1-124 --fuse A.,B. --near 0.2 --far 6
cd ../..
python -m wap pack examples/mannequin_demo/shot.json
python -m wap check examples/mannequin_demo/packages/demo_punch
```

`check`가 모델 파일 이름이 아직 비어 있다고 알려 주는데, 정상입니다. 실제로 생성하려면 `workflows/models.json`과 `.env`를 채운 뒤
`python -m wap submit <패키지> --confirm`을 실행하세요 (유료, 패키지당 1회).
