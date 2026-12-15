# 解説動画の作り方（1回で全部やる版）

「Q.〇〇？」形式の縦長解説動画（参考：月はなぜ落ちてこない？）を、1回で最後まで仕上げるための手順と道具。
地球の大きさ（2026-12-14-chikyu/build2）で作った方法をまとめたもの。

## 守ること
- 月・ニュートンの題材は使わない（参考動画のまね防止）
- 大げさな言い方をしない。体験談を作らない。事実は出典を確認する
- AIで作った絵・声は表記する。昔の絵は「何の絵・年代・パブリックドメイン」を下に書く。想像図は想像図と書く
- 実在の人の声をまねない

## 1回でやる手順

1. **台本**（story.json）— 見本は `story.example.json`。使う絵は `assets`（images / layers / arts / cutouts）、最後の画面は `title`（kicker, l1, l2, disc, credit）、BGMの切りかえは `bgm_split` に書く
   - 1行目は「え？」となる一言（例：2200年以上前。影の長さから、地球の大きさを計算した人がいる。）
   - 読点ごとに区切る（beat）。1区切り＝字幕1つ。目安は2〜3秒
   - `say`＝読む文（数字はかなで書く）、`cap`＝字幕（数字は算用数字、`|`で改行）、`q`＝左上の問い（最初から出す）、`note`＝下の小さな出典・補足
   - 字幕の型：plain（白文字）／paper（紙メモ）／tag（地図の札・名札）／name（大きい名札）／big（大きい数字）
   - 事実確認を draft.md に表で残す
2. **絵**（目標：1カット3秒前後、画面の種類20以上）
   - 昔の絵（Wikimedia Commons のパブリックドメイン）を先に探す → `pd_info.py "File名"` で権利を確認、upload.wikimedia.org から取得（thumb.wikimedia.org は使えないので upload に置きかえる）。混んでいたら時間をおく
     - 記事の絵の一覧は en.wikipedia.org の `generator=images` が早い（Commons検索はよく混む）
     - UA には連絡先URLを入れる（例 `ClaudeCode-explainer-video/0.1 (https://claude.com/claude-code; ...)`）。ないと429。サイズは1920か960、`?utm`は消す
   - AIの絵：Canva（回数に上限あり）か、ChatGPT/Gemini 用のプロンプトを書いてあなたに作ってもらう（e-prompts.md の書き方）
   - 説明の図はプログラムで描く（anim.html の DIAG に足す）。線が伸びる・ラベルが出る動きを付ける
   - 人物などは rembg で切り抜き、背景は OpenCV で埋めて、前後で違う速さで動かす（img/cut/）。人の肖像画は `u2net_human_seg` の方がきれいに切れる
   - 昔の絵の見せ方：`arts` の `mode:'cover'`（額）か `mode:'cutout'`（暗い背景＋切り抜きを寄せる）
   - Unsplash はアカウントのメール確認が必要。Canvaの背景消しは有料
3. **声**：`gen_voice.py`（Kokoro混ぜ声F、1.25倍）。区切りごとに作るので字幕と声がそろう → timing.json
4. **下見**：`node render.js preview` → prev/ を並べて見る。字幕のはみ出し、重なり、出典の文字のはみ出しを直す
   - 下見には TikTok で隠れやすい場所が赤く重なる（上150px・下380px・右はし140px、目安）。文字やラベルは赤の外に置く。図の下の方にも文字を置かない
5. **書き出し**：`node render.js full && python3 mux.py ../<名前>.mp4`（効果音・BGM・音量そろえは自動）
6. **最後に確認**：最後のタイトル画面の表記（絵：AI生成／声：Kokoro…）、説明欄の表記、事実確認表

## 道具
| ファイル | 役目 |
|---|---|
| anim.html | 画面を描く（カット・字幕・Q札・図・切り抜きの動き・昔の絵の額） |
| render.js | 下見（preview）と全コマ書き出し（full） |
| gen_voice.py | 区切りごとの声と時刻表 |
| mux.py | 声・BGM・効果音を混ぜて mp4 にする |
| kk.py | Kokoro を日本語で動かす（読みは pyopenjtalk） |
| pd_info.py | Commons の絵の権利情報を調べる |

## 環境が消えていたら入れ直すもの
- pip: kokoro-onnx misaki pyopenjtalk-plus fugashi jaconv mojimoji soundfile scipy numpy "rembg[cpu]" opencv-python-headless
- Kokoro モデル：github.com/thewh1teagle/kokoro-onnx の release `model-files-v1.0`（kokoro-v1.0.onnx / voices-v1.0.bin）
- apt: fonts-noto-cjk ffmpeg
- 許可済みの通信先：commons.wikimedia.org / upload.wikimedia.org / media.canva.com / export-download.canva.com
