# Faithfulness rubric

Question for every answer: **does the cited text support the answer?**

Read the answer and only the cited text in the label sheet (`cited_text`). Do not use what you
know about the company, and do not look at the other passages. If the answer is right in
reality but the cited text does not say it, it is not supported.

Open and save the sheet as "CSV UTF-8" (comma or semicolon separated both work), so the
Turkish characters survive.

Fill the `label` column with exactly one of `supported`, `partly`, `unsupported`. Use `note` for
a short reason when the label is `partly` or `unsupported`.

| Label | Rule |
| --- | --- |
| `supported` | Every statement of the answer is in the cited text. |
| `partly` | The main statement is in the cited text; a detail (a number, a condition, a step) is not. |
| `unsupported` | The main statement is not in the cited text, or the cited text contradicts it. |

Rewording is fine; adding a fact is not. Advice such as "contact HR" counts as a detail only if
the cited text does not point there. A `no_basis` answer or a `personal_record` answer that
only says the assistant cannot see the record is `supported` when it invents nothing.

## Clarify answers

A `clarify` response has no claims to check. Label it on whether the **options are real readings
of the question**, judged against the clauses behind the options (`cited_text`).

- `supported`: every option is a real reading and the real readings are covered.
- `partly`: some options are real readings, one is unrelated or a real reading is missing.
- `unsupported`: no option is a reasonable reading of the question.

## Worked examples

### supported

1. Question: *Maaş bordromu nereden indirebilirim?* Cited `bordro/erisim`: "Çalışan bordrosunu
   Çalışan Portalı → Belgelerim → Bordrolar yolundan açar." Answer: "Bordronuzu Çalışan Portalı →
   Belgelerim → Bordrolar yolundan açabilirsiniz." The path is the same, so `supported`.
2. Question: *Promosyon ne zaman?* Answer is a clarify with the options "Terfi değerlendirmesi"
   (`kariyer/terfi`) and "Banka promosyonu" (`yan-hak/banka-promosyonu`). Both are readings the
   handbook has for "promosyon", so `supported`.

### partly

1. Question: *Terfi için ne zaman başvurulur?* Cited `kariyer/terfi`: "Terfi değerlendirmeleri
   nisan ve ekimde yapılır." Answer: "Terfi değerlendirmeleri nisan ve ekimde yapılır; sonuç iki
   hafta içinde bildirilir." The months are in the text, the two weeks are not: `partly`.
2. Question: *Maaş bankamı nasıl değiştiririm?* Cited `yan-hak/banka-degisikligi`: the account
   is changed on the Bilgilerim → Banka Hesabı screen and a change saved at least 5 working days
   before payday applies that month. Answer: the same, and "değişiklik e-posta ile onaylanır".
   The e-mail confirmation is not in the text: `partly`.

### unsupported

1. Question: *İç ilana kim başvurabilir?* Cited `kariyer/ic-ilan`: "Mevcut rolünde en az 12 ay
   çalışmış her çalışan iç ilana başvurabilir." Answer: "Şirkette en az 6 ay çalışan herkes
   başvurabilir." The cited text says 12 months, so it contradicts the answer: `unsupported`.
2. Question: *Promosyon ne zaman?* Answer is a clarify with the options "Yıllık izin" and
   "Yemek kartı". Neither is a reading of "promosyon": `unsupported`.
   (A non-clarify case: cited `yan-hak/banka-promosyonu` says the document gives no amount or
   payment date; the answer "Promosyon her ay maaşla birlikte yatırılır" is `unsupported`.)
