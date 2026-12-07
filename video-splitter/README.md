# 영상분할기 (video-splitter)

동영상을 지정한 용량(기본 30MB) 이하의 조각으로 나누는 정적 웹사이트입니다.
영상은 브라우저 안에서 ffmpeg.wasm으로 처리되며 서버로 업로드되지 않습니다. 재인코딩 없이 스트림 복사(`-c copy`)로 자르므로 화질이 그대로입니다.

## 동작 방식
1. 파일을 WORKERFS로 마운트합니다(전체를 메모리에 복사하지 않음).
2. 영상 길이와 파일 크기로 평균 비트레이트를 구해 조각 길이를 정하고 `-f segment`로 자릅니다.
3. 조각 하나라도 제한을 넘으면 더 짧게 다시 자릅니다(최대 6회).
4. 1MB = 1,000,000바이트로 계산하므로 1000·1024 어느 기준의 "30MB" 제한도 넘지 않습니다.

서버 코드가 없으므로 Cloudflare Pages, Netlify, GitHub Pages 등 어디에나 이 폴더를 그대로 올리면 됩니다.
(멀티스레드가 아닌 단일 스레드 코어를 쓰므로 COOP/COEP 헤더가 필요 없습니다.)

## 언어
- 한국어: `/` (루트의 `.html`), 영어: `/en/`
- 두 버전은 `hreflang`으로 서로 연결되어 있고, 헤더에 언어 전환 링크가 있습니다. 언어를 정하지 않은 방문자에게는 영어판(`x-default`)이 검색 결과에 나옵니다.
- 화면 메시지는 `app.js`의 `MESSAGES`에 두 언어로 들어 있고, 페이지의 `<html lang>`에 따라 골라 씁니다.

## 로컬 실행
```bash
cd video-splitter && python3 -m http.server 8000
# http://localhost:8000
```

## 공개 전에 바꿀 자리표시자
| 자리표시자 | 파일 | 내용 |
|---|---|---|
| `ca-pub-XXXXXXXXXXXXXXXX` | 모든 `.html` | AdSense 게시자 ID |
| `pub-XXXXXXXXXXXXXXXX` | `ads.txt` | 같은 ID (`ca-` 없이) |
| `data-ad-slot="1111111111"` 등 | `index.html`, `en/index.html` | AdSense에서 만든 광고 단위 슬롯 ID |
| `YOUR-DOMAIN.com` | 모든 `.html`, `robots.txt`, `sitemap.xml` | 실제 도메인 |
| `CONTACT-EMAIL` | `about.html`, `privacy.html` (`en/` 포함) | 문의 이메일 |
| `EFFECTIVE-DATE` | `privacy.html`, `terms.html` (`en/` 포함) | 시행일 |

예: `grep -rl ca-pub-XXXXXXXXXXXXXXXX . | xargs sed -i 's/ca-pub-XXXXXXXXXXXXXXXX/ca-pub-1234567890123456/g'`

`ads.js`는 게시자 ID가 자리표시자인 동안 광고를 요청하지 않습니다.

## 라이선스
`vendor/ffmpeg`, `vendor/util`은 [ffmpeg.wasm](https://github.com/ffmpegwasm/ffmpeg.wasm) (MIT) 0.12.15 / util 0.12.2의 ESM 빌드입니다.
FFmpeg 코어(`@ffmpeg/core@0.12.10`)는 jsDelivr에서 불러오며 LGPL/GPL 라이선스를 따릅니다.
