# CineVeil

> 영화 리뷰에서 감상은 남기고 사건을 가리기 위해, 담화 문맥과 영화 배경지식이 스포일러 판별에 어떤 역할을 하는지 탐구합니다.

인공지능언어학 개인 프로젝트 · 황연주

## 목차
[시연](#시연) · [연구 질문](#연구-질문) · [주요 기능](#주요-기능) · [시스템 구조](#시스템-구조) · [실행 방법](#실행-방법)

## 시연

![영화 탐색](docs/home.png)

**탐색**에서 기생충을 검색해 2019년 작품을 선택하고 내 영화에 담습니다. **LAB**에서는 인셉션 리뷰에 적용한 가림 기준을 바꿔 봅니다.

![인셉션 문장 가림 실험](docs/lab.png)

### 실시간 리뷰 검사

![문장 가림과 주변 문맥 비교](docs/review.png)

로컬 서버에서 **리뷰 검사 → 영어 예문 → 검사하기**를 선택합니다. 가상 예문의 첫 감상 문장은 단독 점수 0.0654를 받았지만 뒤의 사건 서술을 붙이면 구간 점수가 0.8689까지 오릅니다. 문맥에 포함된 다른 문장도 점수에 영향을 주므로 구간 점수를 중심 문장의 판정으로 해석할 수 없습니다. 가림에는 단독 점수 또는 선택한 영화의 검색 근거를 반영한 결합 점수를 사용합니다. 한 번에 12문장, 2,000자까지 검사하며 256토큰을 넘긴 입력에는 잘림 안내를 표시합니다.

기존 과제의 가중치를 설치한 뒤 Downloads에 검수 CSV가 있으면 `python verify_model.py`로 대조할 수 있습니다. CPU 재실행에서 인셉션 66개 중 64개의 점수 차이가 0.001 이하였고 최대 절대 차이는 0.00182였습니다. 아래 세 조건의 가림 수와 탐지 수는 모두 일치했습니다. 한국어 48건에서는 0.50 기준 양성 예측이 0건으로 실제 스포일러 14건을 놓쳤습니다. 이 결과는 추가 학습 이전의 기준선입니다.

서버 실행 후 `python scripts/check_review.py`로 브라우저 동작을 검사합니다. 오프라인 단일 HTML은 모델 추론을 지원하지 않습니다.

### 영화별 판별과 대화

![결합 판별](docs/combined.png)

**리뷰 검사 → 인셉션 근거 비교 예문 → 검사하기**에서 같은 임계값으로 두 방식을 전환합니다. 시연 문장에는 검색 자료와 일치하는 구절이 있어 성능 평가에는 사용할 수 없습니다.

- 영화 ID로 전체 줄거리를 제한하고 MiniLM 문장 코사인과 단어 TF-IDF 코사인 × 0.65의 합으로 정렬합니다. 대표 다섯 편에만 한영 인명·소품 사전을 적용합니다. 일부 지시 표현에는 앞 문장을 붙입니다.
- 공개 소개가 있는 경우 소개 유사도가 줄거리 유사도보다 0.04 이상 낮지 않으면 추가 가림을 보류합니다. 소개가 없으면 이 비교를 생략합니다. 소개에 없다는 사실만으로 스포일러를 확정할 수 없습니다.
- Qwen3가 사건 공개와 감상·근거 부족 중 하나를 고릅니다. 사건 공개 후보에 한해 의미 유사도가 0.45 이상이면 0.22, 0.60 이상이면 0.40을 더합니다. 사전 확장 시 어휘 점수를 함께 사용하며 세부 예외 규칙은 [pipeline.py](pipeline.py)에 있습니다. 합산 결과의 상한은 1입니다. 이 값은 확률이 아니며 가중치는 별도 평가가 필요한 실험 설정입니다.

![영화 추천](docs/chat.png)

**작품 보기 · AI 대화 → 비슷한 영화 추천**에서 공통 장르 비율, 같은 감독 여부, 투표 수로 정렬한 추천작을 엽니다. 보호 모드에서는 전체 줄거리를 조회하지 않습니다. 허용 시 영어 원문을 제시하며 짧은 결말 질문에는 마지막 세 문장을 우선합니다. 같은 작품 내 일부 후속 질문에 이전 질문을 붙입니다. 영화나 모드를 바꾸면 대화를 비웁니다. 생성문 대조 실패 시 검색 원문으로 대체합니다.

## 연구 질문

“결말이 슬펐다”와 “해피엔딩이라 좋았다”는 모두 감상을 표현합니다. 두 번째 문장은 결말의 유형까지 공개합니다. 문장에 담긴 정보가 어디까지 영화의 전개를 드러내는지 어떻게 판별할 수 있을까요?

기존 XLM-R은 리뷰 전체에 달린 IMDb 라벨을 학습했습니다. 인셉션 리뷰 4건에서 분리한 66개 단위에 이 모델을 적용해 직접 검수한 라벨과 비교했습니다. 검수 라벨은 AI 초안을 작성자가 확인해 확정했습니다.

| 가림 임계값 | 가린 수 | 탐지 / 실제 스포일러 | 안전한데 가린 수 |
|---|---:|---:|---:|
| 0.40 | 2 | 1 / 14 | 1 |
| 0.10 | 11 | 4 / 14 | 7 |
| 0.05 | 59 | 13 / 14 | 46 |

0.05에서 읽을 수 있는 단위는 7개뿐입니다. 다음 실험에서는 대명사의 지시 대상을 해석할 수 있도록 앞뒤 문장을 추가하고, 언급한 사건이 해당 영화에서 이미 공개된 설정인지 영화별 검색으로 확인합니다. 한 작품의 예비 결과이므로 다른 영화에 일반화하기 어렵습니다.

## 주요 기능

- 4차 구현 · 실시간 XLM-R 리뷰 검사, 전체 영화 검색, 76편 상세 정보, 브라우저 찜 목록, 저장된 점수 기반 임계값 실험
- 영화 질문 · 보호 모드에서 감독, 개봉 연도, 장르를 데이터로 조회합니다. 줄거리 허용 시 다국어 의미 검색과 TF-IDF를 결합하고, Qwen3가 생성한 인용이 검색 원문에 포함되는지 확인합니다. 원문과 일치해도 답변이 질문과 어긋날 수 있습니다.
- 다음 단계 · 추가 파인튜닝, 독립 검수 자료로 결합 규칙 평가, 문맥 조건별 실험

## 시스템 구조

```mermaid
flowchart LR
  A[과제 CSV] --> B[Python 검증 및 추출]
  B --> C[영화 메타데이터] --> D[React 영화 탐색]
  B --> E[모델 점수와 검수 라벨] --> F[LAB 임계값 실험]
  D --> G[브라우저 찜 목록]
  H[리뷰 문장] --> I[XLM-R]
  H --> J[영화별 MiniLM 및 TF-IDF 검색]
  J --> K[Qwen3 사건 서술 판정]
  I --> L[가림 점수 비교]
  K --> L
```

## 실행 방법

Node.js 22 및 npm 기준입니다. 원본 리뷰나 모델 없이 1차 화면을 실행할 수 있습니다.

```sh
npm ci
npm run dev
```

오프라인 시연 파일 생성에는 Python 3.13을 사용했습니다.

```sh
npm run build
python scripts/offline.py
```

브라우저에서 `dist/CineVeil.html`을 엽니다. Microsoft Edge와 Python Playwright가 설치된 환경에서 `python scripts/check.py`로 화면 검사를 실행합니다.

개인 과제 CSV를 보유한 경우에만 `python scripts/prepare.py 원본폴더`로 76행 표본과 검수 파일을 검증하고 추출 자료를 다시 만듭니다. 원문 리뷰, 모델 가중치 및 인증 정보는 저장소에서 제외했습니다.

영화 식별 정보는 [MoviePlotEmbeddingsDataset](https://huggingface.co/datasets/NiklasAbraham/MoviePlotEmbeddingsDataset)의 과제용 표본에서 가져왔습니다. 평가 자료는 [IMDb Spoiler Dataset](https://www.kaggle.com/datasets/rmisra/imdb-spoiler-dataset) 기반 과제의 검수 결과입니다. 포스터 및 배경은 Cinemeta가 제공한 MetaHub 이미지 URL로 표시하며 연결 실패 시 Canvas 그래픽을 사용합니다.

## 로컬 AI 서버

1. Python 환경에 torch, scikit-learn, transformers==4.57.6, safetensors, sentencepiece를 설치합니다.
2. [전체 영화 자료](https://huggingface.co/datasets/NiklasAbraham/MoviePlotEmbeddingsDataset/tree/3300dbea0b3c5891c48eb7c468116c1062ccb8a9)의 final_dataset.csv로 `python scripts/catalog.py 전체CSV경로`를 실행합니다. 76행 과제 표본과 별도입니다.
3. [다국어 MiniLM](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2)의 모델과 토크나이저를 `.local/encoder`에, [Qwen3-0.6B](https://huggingface.co/Qwen/Qwen3-0.6B) 모델과 토크나이저를 `.local/qwen`에 준비합니다. 리뷰 검사에는 개인 과제의 xlmr_spoiler 폴더 또는 ZIP을 Downloads에 두고 `python scripts/import_model.py`로 가져옵니다.
4. `npm run build` 후 `python server.py`를 실행하고 [로컬 사이트](http://127.0.0.1:8767/)에 접속합니다. 이 서버는 개인 시연 전용입니다. 브라우저 검사는 서버를 실행한 상태에서 진행합니다.

서버가 실행 중일 때 `python scripts/test_live.py`와 `python scripts/check_combined.py`로 API와 결합 판별 화면을 확인합니다.

## 문장 검수와 추가 학습

1. [IMDb 원본 ZIP](https://www.kaggle.com/datasets/rmisra/imdb-spoiler-dataset)을 `.local/imdb.zip`에 준비합니다. 기존 과제의 검수 CSV 세 파일은 Downloads에서 읽습니다. `python scripts/sample_labels.py`로 영화 6편의 리뷰 60개에서 한 문장씩 뽑습니다. 영화마다 사건 관련 영어 표현이 포함된 후보군에서 6개, 나머지 후보군에서 4개를 추출하므로 자연 발생 비율을 대표하지 않습니다.
2. `python label_server.py`로 [로컬 검수 도구](http://127.0.0.1:8770/)를 엽니다. 앞뒤 문장을 참고해 강조 문장만 안전·애매·스포로 검수합니다. 원문과 판단은 로컬에만 저장합니다.
3. `python tune.py --prepare`로 고정한 XLM-R의 첫 토큰 특징을 계산합니다. 임시 라벨로 분류층 업데이트 경로를 확인하고 임시 모델은 폐기합니다.
4. 검수 완료 후 `python tune.py`를 실행합니다. 의도적으로 건너뛴 문장이 있을 때만 `--allow-skipped`를 붙입니다. 학습은 스타워즈 IV·V, 터미네이터 2, 다크 나이트에서 최대 40건, 평가는 인셉션과 스타워즈 VI에서 최대 20건입니다. 애매와 미검수는 이진 평가에서도 제외합니다. 영화 분리는 이번 추가 학습에 적용되며 기존 기초 연구와 독립적인 새 영화 테스트는 아닙니다.
5. 분류층만 AdamW로 5 epoch 학습합니다. 기존 모델과 같은 0.40 기준에서 성능을 비교합니다. 결과는 `.local/metrics.json`, 분류층은 `.local/adapted_head.safetensors`에 저장합니다. 앱에서 재검사 시 추가 학습 적용 여부를 선택할 수 있습니다. 소규모 영어 자료만으로 한국어 개선 여부를 판단할 수 없습니다.

## 무료 배포 준비

[Hugging Face Docker Spaces](https://huggingface.co/docs/hub/spaces-sdks-docker) CPU Basic을 기준으로 배포 구성을 작성했습니다. Space 전용 README에는 deploy/SPACE.md를 사용합니다. Dockerfile과 .dockerignore, 빌드에 필요한 소스만 전달합니다. 검수 원본과 가중치가 든 .local, 인증 파일은 업로드하지 않습니다. 저장소 자체가 공개될 수 있으니 검수 도구와 리뷰 원문을 제외합니다.

별도 비공개 모델 저장소에 원본 모델과 토크나이저를 준비하고 Space 변수 CINEVEIL_MODEL_REPO와 해당 저장소만 읽을 수 있는 Secret CINEVEIL_MODEL_READ를 설정합니다. 추가 학습 분류층도 준비된 경우에만 CINEVEIL_USE_HEAD=1을 사용합니다. 원격 빌드와 공개 접속은 별도로 확인해야 합니다.
