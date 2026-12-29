# 민수 고정 사인 이미지

- 원본: `data/profiles/4_autograph.png`
- 공개 주소: `/profiles/4_autograph.png`
- 제작: 내장 `image_gen` 도구로 원본 한 장을 생성하고 프로젝트에 복사했다. CLI 대체 경로는 사용하지 않았다.
- 동작: 사인 요청은 `classify → autograph`로 보내고 저장된 같은 파일의 주소를 반환한다. 모델·이미지 생성기·사진 한도 저장소를 호출하지 않는다.
- 한도: 일반 사진 생성의 하루 세 장 한도에서 제외한다. 사진 한도를 모두 쓴 팬도 사인 이미지를 받을 수 있다.
- 응답: SSE는 `status(send_autograph) → token → done(photo_url: /profiles/4_autograph.png)`, JSON은 같은 URL을 `photo_url`에 담는다.
- 범위: 현재 준비된 사인 원본은 4번 민수의 이미지다. 다른 아이돌의 사인 파일이 없으면 준비되지 않았다는 안내와 `photo_url: null`을 반환한다.

## 검증 결과

- 메모리 DB에서 일반 사진 한도를 세 장 채운 뒤 다섯 가지 사인 표현을 반복 요청해 같은 URL을 받았다. 요청 후 한도는 여전히 세 장이다.
- 모델·사진 생성기·사진 예약 호출이 발생하면 실패하도록 한 검증을 통과했다.
- JSON·SSE·대화 저장·고정 PNG의 200 및 image/png 응답을 확인했다. 정적 응답의 바이트는 저장된 원본과 일치한다.
- 파일 누락 안내, 사인 감사 인사·수학 질문의 일반 대화 분류, 거절 규칙의 우선 적용을 확인했다.
- 원본 SHA-256: `e9abca2b18af7f59b946a367816511b7bb4f5016101c88a54d2a201a32475d66`.
- 실제 8000·8017번 API를 모두 재시작한 뒤 기존 둘리 계정의 JSON·SSE 요청에서도 같은 PNG와 저장 결과를 확인했다. 일반 사진 사용량은 요청 전후 모두 세 장이었다.

## 생성 프롬프트

```text
Use case: logo-brand
Asset type: a fixed autograph image asset for a fictional virtual idol chatbot.
Primary request: Create one original handwritten Korean autograph for the fictional idol named 민수. He is a reserved, cool, 30-year-old composer; reflect this in a clean, restrained, stylish pen signature.
Text (verbatim): "민수". These are exactly the two Korean Hangul syllables 민 and 수, in that order. Keep the name legible even though the strokes are handwritten and expressive.
Style: authentic flowing black ink pen strokes, a subtle confident underline flourish integrated into the signature, crisp high-contrast edges.
Composition: a single signature centered in a spacious wide horizontal composition on a pure white flat background. This is the finished reusable signature asset itself, not a photograph or mockup of an object.
Constraints: only the name 민수; no extra words, dates, captions, Latin lettering, logos, watermarks, people, hands, pens, paper texture, borders, seals, or legal documents. Invent an original signature, without copying any real person's autograph.
```
