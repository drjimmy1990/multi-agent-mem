# دليل الذاكرة المشتركة وأرشيف السيشنز

**GitNexus** لخريطة الكود والتبعيات. **MemPalace** لقرارات المشاريع وتسليم الشغل وملخصات السيشنز. **الأرشيف المحلي** بيحفظ اسم السيشن وتواريخها ونصها ومرجعها، عشان تقدر ترجع للتفاصيل وقت الحاجة.

## الملفات

| الملف | وظيفته |
| --- | --- |
| [`AGENTS.md`](AGENTS.md) | نقطة البداية لو بتسلّم الحزمة لأي agent. |
| [`Setup-Memory.ps1`](Setup-Memory.ps1) | يثبت MemPalace 3.12.0 في بيئة Python مستقلة، ينزّل EmbeddingGemma، يشغّل السيرفر محليًا، ويتحقق من اتصال MCP. |
| [`Start-Memory.ps1`](Start-Memory.ps1) | يشغّل السيرفر أوفلاين بعد تنزيل الموديل. |
| [`GLOBAL-RULES.md`](GLOBAL-RULES.md) | النص اللي يتحط مرة واحدة في تعليمات المستخدم للأدوات التلاتة. |
| [`ARCHIVE-RUNBOOK.md`](ARCHIVE-RUNBOOK.md) | خطوات بناء المستورد ومعالجة السيشنز وتلخيصها وفهرستها واختبارها. |
| [`session-summary.schema.json`](session-summary.schema.json) | شكل JSON موحد للملخصات، سواء طلعت من Luna أو موديل محلي. |

الحزمة بتجهّز **سيرفر الذاكرة والقواعد**. توثيق الأرشفة هو مواصفات تنفيذ المستورد، وتشغيل الإعداد وحده ما بيقرأش سيشنز التطبيقات.

## إعداد جهاز Windows جديد

1. فك الحزمة في فولدر ثابت. جهّز `uv` وPowerShell واتصال إنترنت للإعداد الأول. من فولدر الحزمة شغّل:

   ```powershell
   powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\Setup-Memory.ps1 -InstallGlobalRules
   ```

   مسار البيانات الافتراضي `%LOCALAPPDATA%\SharedAgentMemory`. تقدر تغيّره بـ `-InstallRoot 'D:\SharedAgentMemory'` وتغيّر البورت بـ `-Port 8766`. نفس الأمر ينفع يتكرر. `-InstallGlobalRules` بيضيف بلوك القواعد للملفات الموجودة من غير ما يستبدل بقية التعليمات. شيل الاختيار لو هتضيف القواعد يدويًا. بعد تنزيل الموديل، السيرفر بيشتغل بدون API key.

2. وصّل الأدوات بنفس عنوان **Streamable HTTP**. استخدم الأوامر المتاحة عندك، واستبدل البورت لو اخترت بورت مختلف:

   ```powershell
   codex mcp add mempalace --url http://127.0.0.1:8765/mcp
   claude mcp add --scope user --transport http mempalace http://127.0.0.1:8765/mcp
   agy mcp add --type http mempalace http://127.0.0.1:8765/mcp
   ```

   لو الواجهة هي اللي بتستخدمها، ضيف `mempalace` من إعدادات MCP. في Antigravity حط الرابط في `serverUrl`. لو فيه اتصال باسم `mempalace` بالفعل، راجع عنوانه قبل تغييره. [Codex](https://learn.chatgpt.com/docs/extend/mcp?surface=cli) · [Claude Code](https://code.claude.com/docs/en/mcp) · [Antigravity](https://antigravity.google/docs/mcp/)

3. افتح سيشن جديدة في كل أداة واطلب `mempalace_status`. بعد كده احفظ قرار تجريبي من أداة واطلبه من أداة تانية على نفس الـ `wing`. لإعادة تشغيل السيرفر يدويًا لاحقًا، شغّل نسخة `Start-Memory.ps1` اللي اتنسخت في مسار التثبيت ومرّر `-InstallRoot` و`-Port` المستخدمين. لو عايزه يبدأ مع تسجيل الدخول، استخدم نفس أمر التشغيل في Windows Task Scheduler بحسابك.

## لو بتضيف القواعد يدويًا

لو السيرفر موجود بالفعل، استخدم مسار تثبيته الفعلي مع `-InstallRoot`. على الجهاز اللي اتجهّز في الشات ده المسار هو `D:\DEV\memory`. اختيار `-InstallGlobalRules` بيستخدم `install_rules.py` لتحديث البلوك المُدار مع الحفاظ على النص المحيط وترميز الملف. لو السكربت لقى بلوك ناقص أو مكرر بيحدد الملف المطلوب مراجعته.

انسخ محتوى [`GLOBAL-RULES.md`](GLOBAL-RULES.md) مرة واحدة في ملف التعليمات الفعّال عندك:

| الأداة | الملف العام |
| --- | --- |
| Codex | `%USERPROFILE%\.codex\AGENTS.md`، أو داخل `CODEX_HOME` لو متحدد. لو فيه `AGENTS.override.md` فعّال، ضيف البلوك فيه. |
| Claude Code | `%USERPROFILE%\.claude\CLAUDE.md` |
| Antigravity | `%USERPROFILE%\.gemini\config\GEMINI.md`، أو استخدم ملف القواعد العام اللي معتمد عليه عندك. |

افتَح سيشن جديدة بعد التعديل. القواعد دي بتعرّف الـ agent إمتى يبحث، إمتى يحفظ، وإزاي يربط القرار بمصدره. تعليمات المشروع تقدر تحدد `wing` ثابت. [Codex AGENTS.md](https://learn.chatgpt.com/docs/agent-configuration/agents-md) · [Claude Code memory](https://code.claude.com/docs/en/memory) · [Antigravity rules](https://antigravity.google/docs/rules/)

## مثال سريع للاستخدام

قول للـ agent «كمّل مشكلة تسجيل الدخول في مشروعنا، وارجع لآخر تسليم والقرار الساري». يبدأ من `handoff` و`decisions` في الـ `wing` الخاص بالمشروع. لو قلت «هات السيشن اللي ناقشنا فيها المشكلة في نوفمبر»، يبحث في `sessions` ويرجّع العنوان والتاريخ والملخص والمرجع. لو المهمة خلصت، يسجّل النتيجة والمصدر والخطوة الجاية.

**للأرشفة:** سلّم الـ agent [`AGENTS.md`](AGENTS.md) واطلب منه يتبع الـ runbook. Luna على دفعات صغيرة مناسب لو اخترت معالجة سحابية لملخصات السيشنز. لو النص لازم يفضل على الجهاز، اختار موديل محلي. التلخيص بيكتب الملخص، وEmbeddingGemma بيفهرسه للبحث.

**نص تبعته لأي agent مع الحزمة:** «اقرأ `AGENTS.md` و`README.md`، واستخدم سيرفر MemPalace الحالي لو موجود أو جهّز واحد على جهازي. وصّل أدواتي وضيف قواعد الذاكرة من `GLOBAL-RULES.md` مع الحفاظ على إعداداتي. لو المهمة هي أرشفة السيشنز، اتبع `ARCHIVE-RUNBOOK.md` وابدأ بعينة صغيرة، وورّيني إيه اللي اتفهرس وإيه اللي محتاج مراجعة».

**للنسخ الاحتياطي:** احتفظ بنسخة خاصة من `archive` و`palace` بعد إيقاف الكتابة أو باستخدام نسخ متسقة لقواعد البيانات. لما تشارك الحزمة، ابعت ملفات الإعداد والتوثيق فقط. بيانات الذاكرة وملفات السيشنز شخصية.
