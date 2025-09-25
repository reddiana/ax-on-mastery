# 커스텀 로딩을 위해 `Surya`를 통한 문서 구조 분석

## 배경
`Surya`는 문서의 레이아웃을 분석하고 구조화하는 도구입니다. 이를 통해 문서 내의 텍스트 블록, 이미지, 표 등을 식별하고 분류할 수 있습니다. `Surya`는 특히 PDF 문서에서 유용하며, OCR(광학 문자 인식) 기능도 포함하고 있어 이미지 기반 문서에서도 텍스트를 추출할 수 있습니다.

아래에서 `Surya`의 설치 및 사용 방법을 단계별로 설명합니다.

`Conda`를 사용하는 이유는 중요한 의존성인 `PyTorch`의 설치를 용이하게 하기 위함입니다. `PyTorch`는 다양한 버전과 빌드 옵션이 존재하므로, `Conda`를 통해 환경을 관리하는 것이 충돌을 방지하는 데 도움이 됩니다.

특히 `2.3.0` 버전부터 `PyTorch`는 `Intel` 기반의 `Mac` 지원을 중지하였으므로 이 경우를 위해 아래에 기술된 바와 같이 `Conda`를 통한 설치를 권장합니다.

---

## 1. `Suray` 설치

### 1.1. `Surya` 소스 클론

```bash
git clone https://github.com/shkim4u/surya.git
```

### 1.2. `Conda` 환경 생성 및 활성화

```bash
conda create -y -n surya-py311 python=3.11.11
conda activate surya-py311
```

### 1.3. `Surya` 의존성 설치

> 📕 (참고)<br>
> * (필독) https://pytroubles.com/en/posts/id21-install-pytorch-on-macos-resolve-no-matching-distribution-found-on-intel-pip-2-x-via-conda
> * https://pytorch.org/get-started/locally/

```bash
# PyTorch 및 torchvision 설치
conda install pytorch torchvision -c pytorch

# PyTorch 설치 확인
python -c "
import torch
x = torch.rand(5, 3)
print(x)
"

# Surya 의존성 설치
pip install surya-ocr
```

---

## 2. `Surya` 사용

### 2.1. `Surya`를 통한 레이아웃 분석

```bash
python detect_layout.py samples/WON-Corporate-Deposit-Term-Product.pdf
```
