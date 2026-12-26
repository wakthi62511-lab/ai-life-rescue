const pages=["Emergency","Recovery","Safety","Dashboard","Chat","Research","Agents","Tasks","Skills","Models","Automation","Browser","Builder","Studio","Files","Memory","Integrations","Tools","Help","Settings"];
let page="Dashboard";let CURRENT_USER=null;const TASK_PROMPTS={cv:"আমার জন্য একটি CV বানিয়ে দাও। আমার নাম: , যে পদের জন্য আবেদন: , অভিজ্ঞতা: , শিক্ষা: , দক্ষতা: । যা যা লাগবে সহজ বাংলায় একটা একটা করে জিজ্ঞেস করো।",job:"আমাকে চাকরির জন্য তৈরি করো — cover letter আর interview practice। পদের নাম: , কোম্পানি: , আমার অভিজ্ঞতা: । সহজ বাংলায় শুরু করো।",study:"আমাকে পড়া বুঝিয়ে দাও সহজ বাংলায়। বিষয়: , পরীক্ষা কবে: , কোন অংশটা কঠিন লাগছে: । ছোট ছোট ধাপে বুঝিয়ে শেষে ৩টা practice প্রশ্ন দাও।",whatsapp:"আমার ব্যবসার জন্য WhatsApp reply লিখে দাও। ব্যবসা: , কাস্টমার যা বলেছে: , আমি যা বলতে চাই: । ভদ্র আর ছোট করে ৩টা option দাও।",scam:"⚠️ Paste korar age OTP/PIN/NID/password muche din — egulo kokhono paste korben na। এই মেসেজ/লিংকটা scam কিনা যাচাই করে দাও, সহজ বাংলায় কারণসহ বলো। মেসেজটা এখানে paste করছি: ",invoice:"আমার জন্য একটি invoice বানিয়ে দাও। ব্যবসার নাম: , কাস্টমারের নাম: , কাজ/পণ্য: , টাকার পরিমাণ: ।"};try{const _qp=new URLSearchParams(location.search).get("page");if(_qp&&pages.includes(_qp))page=_qp;const _tk=new URLSearchParams(location.search).get("task");if(_tk&&TASK_PROMPTS[_tk]){sessionStorage.setItem("alr_task",_tk);page="Chat"}if("serviceWorker" in navigator)navigator.serviceWorker.register("/sw.js").catch(()=>{})}catch(e){}if(localStorage.getItem("alr_sidebar")==="1")document.body.classList.add("collapsed");let LANG=localStorage.getItem("alr_lang")||"en";
const I18N={bn:{Advanced:"অ্যাডভান্সড",Emergency:"জরুরি",Recovery:"অ্যাকাউন্ট উদ্ধার",Safety:"নিরাপত্তা",Dashboard:"ড্যাশবোর্ড",Chat:"চ্যাট",Research:"গবেষণা",Agents:"এজেন্ট",Tasks:"কাজ",Skills:"দক্ষতা",Models:"মডেল",Automation:"অটোমেশন",Browser:"ব্রাউজার",Builder:"বিল্ডার",Studio:"স্টুডিও",Files:"ফাইল",Memory:"স্মৃতি",Integrations:"ইন্টিগ্রেশন",Tools:"টুলস",Help:"সাহায্য",Settings:"সেটিংস"},
hi:{Emergency:"आपातकाल",Recovery:"खाता पुनर्प्राप्ति",Safety:"सुरक्षा",Dashboard:"डैशबोर्ड",Chat:"चैट",Research:"अनुसंधान",Agents:"एजेंट",Tasks:"कार्य",Skills:"कौशल",Models:"मॉडल",Automation:"ऑटोमेशन",Browser:"ब्राउज़र",Builder:"बिल्डर",Studio:"स्टूडियो",Files:"फ़ाइलें",Memory:"स्मृति",Integrations:"एकीकरण",Tools:"टूल्स",Help:"सहायता",Settings:"सेटिंग्स"},
ur:{Emergency:"ایمرجنسی",Recovery:"اکاؤنٹ بحالی",Safety:"حفاظت",Dashboard:"ڈیش بورڈ",Chat:"چیٹ",Research:"تحقیق",Agents:"ایجنٹس",Tasks:"کام",Skills:"مہارتیں",Models:"ماڈلز",Automation:"آٹومیشن",Browser:"براؤزر",Builder:"بلڈر",Studio:"اسٹوڈیو",Files:"فائلیں",Memory:"یادداشت",Integrations:"انضمام",Tools:"ٹولز",Help:"مدد",Settings:"ترتیبات"}};
function tr(x){return (I18N[LANG]&&I18N[LANG][x])||x}
const BN={
"Advanced":"অ্যাডভান্সড","Emergency":"জরুরি","Dashboard":"ড্যাশবোর্ড","Chat":"চ্যাট","Research":"গবেষণা","Agents":"এজেন্ট","Tasks":"কাজ","Skills":"দক্ষতা","Models":"মডেল","Automation":"অটোমেশন","Browser":"ব্রাউজার","Builder":"বিল্ডার","Studio":"স্টুডিও","Files":"ফাইল","Memory":"স্মৃতি","Integrations":"ইন্টিগ্রেশন","Tools":"টুলস","Help":"সাহায্য","Settings":"সেটিংস",
"Logout":"লগআউট","Loading…":"লোড হচ্ছে…","Login":"লগইন","Welcome back.":"আবার স্বাগতম।","Username":"ব্যবহারকারীর নাম","Password (min 8 characters)":"পাসওয়ার্ড (কমপক্ষে ৮ অক্ষর)","Create account":"অ্যাকাউন্ট তৈরি করুন","👋 Create your account (first setup)":"👋 আপনার অ্যাকাউন্ট তৈরি করুন (প্রথম সেটআপ)","🔐 Login":"🔐 লগইন","First account becomes admin.":"প্রথম অ্যাকাউন্ট অ্যাডমিন হবে।","Invitation token (optional)":"আমন্ত্রণ টোকেন (ঐচ্ছিক)","Create free account":"ফ্রি অ্যাকাউন্ট তৈরি করুন","New here? Create a free account — first 2 months early access free, no card.":"নতুন? ফ্রি অ্যাকাউন্ট তৈরি করুন — প্রথম ২ মাস early access ফ্রি, কার্ড লাগবে না।","🆘 Emergency numbers (no login needed)":"🆘 জরুরি নম্বর (লগইন লাগবে না)","Login required":"লগইন প্রয়োজন",
"💙 Crisis support":"💙 সংকটকালীন সহায়তা","⛑ First aid (general information only)":"⛑ প্রাথমিক চিকিৎসা (শুধু সাধারণ তথ্য)","👨‍👩‍👧 My emergency contacts":"👨‍👩‍👧 আমার জরুরি যোগাযোগ","Login to save your own contacts.":"নিজের যোগাযোগ সংরক্ষণে লগইন করুন।","Login to save your own emergency contacts.":"নিজের জরুরি যোগাযোগ সংরক্ষণে লগইন করুন।","Name":"নাম","Phone +880...":"ফোন +880...","Relation":"সম্পর্ক","Save contact":"যোগাযোগ সংরক্ষণ","Delete":"মুছুন","Last verified:":"সর্বশেষ যাচাই:","Sources:":"উৎস:",
"Beginner help:":"নতুনদের সাহায্য:","Chat = ask AI · Tasks = give work · Studio = make image/video · Builder = website/app · Automation = permissions. Sensitive actions always ask you first. Local art is labelled honestly (not AI diffusion).":"চ্যাট = AI-কে জিজ্ঞেস করুন · কাজ = কাজ দিন · স্টুডিও = ছবি/ভিডিও বানান · বিল্ডার = ওয়েবসাইট/অ্যাপ · অটোমেশন = অনুমতি। সংবেদনশীল কাজে সবসময় আগে আপনার অনুমতি নেওয়া হয়। স্থানীয় আর্ট সৎভাবে চিহ্নিত (AI ডিফিউশন নয়)।","pending tasks":"অপেক্ষমাণ কাজ","running tasks":"চলমান কাজ","completed tasks":"সম্পন্ন কাজ","failed tasks":"ব্যর্থ কাজ","Recent tasks":"সাম্প্রতিক কাজ","No tasks yet":"এখনো কোনো কাজ নেই","Activity":"কার্যকলাপ",
"AI Chat Workspace":"AI চ্যাট কর্মক্ষেত্র","Ask anything / give a task…":"যেকোনো কিছু জিজ্ঞেস করুন / কাজ দিন…","Send":"পাঠান","Plan only":"শুধু পরিকল্পনা","🎤 Voice input":"🎤 ভয়েস ইনপুট","🔊 Read reply":"🔊 উত্তর পড়ুন","🎙 Voice command":"🎙 ভয়েস কমান্ড","Or type voice command: create task … / remember k = v":"অথবা ভয়েস কমান্ড লিখুন: create task … / remember k = v","Run command":"কমান্ড চালান","Thinking…":"ভাবছে…",
"Research Workspace":"গবেষণা কর্মক্ষেত্র","Fetch page text":"পৃষ্ঠার লেখা আনুন","Deep research (live web search + fetched sources + citations)":"গভীর গবেষণা (অনুসন্ধান + উদ্ধৃতি)","Research question":"গবেষণার প্রশ্ন","Deep research":"গভীর গবেষণা","Research title":"গবেষণার শিরোনাম","Notes":"নোট","Save note":"নোট সংরক্ষণ","Fetching…":"আনা হচ্ছে…","Searching…":"খোঁজা হচ্ছে…",
"Parallel Agent Swarm":"সমান্তরাল এজেন্ট দল","Goal for parallel agents":"সমান্তরাল এজেন্টদের লক্ষ্য","Run agents in parallel":"এজেন্টদের সমান্তরালে চালান","Assign via Task":"কাজের মাধ্যমে দায়িত্ব দিন","Agents running in parallel…":"এজেন্টরা সমান্তরালে চলছে…",
"Task Manager":"কাজ ব্যবস্থাপক","Task title":"কাজের শিরোনাম","Description":"বিবরণ","Create + auto-plan":"তৈরি + স্বয়ংক্রিয় পরিকল্পনা","▶ Run (Rescue Mode)":"▶ চালান (রেসকিউ মোড)","Delete task?":"কাজটি মুছবেন?","agent:":"এজেন্ট:",
"Skills Library":"দক্ষতার লাইব্রেরি","Skill name":"দক্ষতার নাম","Steps (tested before activation; dangerous commands rejected)":"ধাপসমূহ (সক্রিয় করার আগে পরীক্ষা; বিপজ্জনক কমান্ড প্রত্যাখ্যাত)","Create draft":"খসড়া তৈরি","Test + activate":"পরীক্ষা + সক্রিয়","Delete skill?":"দক্ষতা মুছবেন?",
"Model Manager (Smart Brain)":"মডেল ব্যবস্থাপক (স্মার্ট ব্রেইন)","AI Provider Status":"AI সরবরাহকারীর অবস্থা","Installed:":"ইনস্টল করা:","Recommended free models":"প্রস্তাবিত ফ্রি মডেল","running":"চলছে","offline":"অফলাইন","none":"কোনোটিই নয়","Provider":"সরবরাহকারী","Status":"অবস্থা","Model":"মডেল","Scope":"পরিধি","local":"স্থানীয়","external":"বাহ্যিক","Real AI":"আসল AI","Last health check":"সর্বশেষ স্বাস্থ্য পরীক্ষা","Instructions":"নির্দেশনা","Yes":"হ্যাঁ","No — fallback replies (not real AI)":"না — ফলব্যাক উত্তর (আসল AI নয়)","No real AI provider is available. Chat replies are honest fallback, not real AI. Free cloud models are busy or unreachable — wait a minute and retry.":"কোনো আসল AI সরবরাহকারী নেই। চ্যাটের উত্তর সৎ ফলব্যাক, আসল AI নয়। সেটআপ গাইড অনুসরণ করুন: Ollama + llama3.2:3b ইনস্টল করুন, অথবা Ember env key বসান।",
"Automation Center / Scheduler":"অটোমেশন কেন্দ্র / সময়সূচী","Title":"শিরোনাম","Action":"কার্যক্রম","Schedule":"সময় নির্ধারণ","Run due now":"বকেয়া এখন চালান","Permissions (explicit control)":"অনুমতি (স্পষ্ট নিয়ন্ত্রণ)","Computer control (allowlist only)":"কম্পিউটার নিয়ন্ত্রণ (শুধু অনুমোদিত তালিকা)","args (echo)":"আর্গুমেন্ট (echo)","Dry-run":"ড্রাই-রান","Execute (confirm)":"কার্যকর করুন (নিশ্চিত করুন)","Background scheduler":"পটভূমি সময়সূচী","Start":"শুরু","Stop":"থামান","Turn on":"চালু করুন","Turn off":"বন্ধ করুন","Execute allowlisted command?":"অনুমোদিত কমান্ড কার্যকর করবেন?",
"Browser Automation (Playwright)":"ব্রাউজার অটোমেশন (Playwright)","installed":"ইনস্টল করা","not installed":"ইনস্টল করা নয়","Screenshot":"স্ক্রিনশট","Open + extract text/links":"খুলুন + লেখা/লিংক বের করুন","Opening…":"খোলা হচ্ছে…",
"Visual Website Builder":"ভিজ্যুয়াল ওয়েবসাইট বিল্ডার","Site name":"সাইটের নাম","Hero heading":"প্রধান শিরোনাম","Hero text":"প্রধান লেখা","Features (one per line)":"বৈশিষ্ট্য (প্রতি লাইনে একটি)","Build website":"ওয়েবসাইট বানান","Templates & Projects":"টেমপ্লেট ও প্রকল্প","Loading templates…":"টেমপ্লেট লোড হচ্ছে…","Project name":"প্রকল্পের নাম","Save project":"প্রকল্প সংরক্ষণ","App Builder":"অ্যাপ বিল্ডার","App name":"অ্যাপের নাম","Generate app zip":"অ্যাপ zip তৈরি করুন","Preview":"পূর্বরূপ","Download HTML":"HTML ডাউনলোড","Download zip":"zip ডাউনলোড","Export zip":"zip রপ্তানি",
"🎨 Image & Video Studio":"🎨 ছবি ও ভিডিও স্টুডিও","Image prompt e.g. calm spa poster":"ছবির প্রম্পট যেমন শান্ত স্পা পোস্টার","Generate local art (not AI diffusion)":"স্থানীয় আর্ট তৈরি করুন (AI ডিফিউশন নয়)","Video slideshow (ffmpeg)":"ভিডিও স্লাইডশো (ffmpeg)","Video title":"ভিডিওর শিরোনাম","One scene text per line":"প্রতি লাইনে একটি দৃশ্যের লেখা","Make slideshow MP4":"স্লাইডশো MP4 বানান","History":"ইতিহাস","No generations yet":"এখনো কোনো তৈরি নেই","Download":"ডাউনলোড","Download PNG":"PNG ডাউনলোড","Download MP4":"MP4 ডাউনলোড","Generating…":"তৈরি হচ্ছে…","Rendering…":"রেন্ডার হচ্ছে…","Vision models:":"ভিশন মডেল:",
"File Manager (sandboxed)":"ফাইল ব্যবস্থাপক (স্যান্ডবক্স)","No files":"কোনো ফাইল নেই","Read":"পড়ুন","Content":"বিষয়বস্তু","Write file":"ফাইল লিখুন","Document Creator":"নথি তৈরি","Create document":"নথি তৈরি করুন","PDF Creator + Reader":"PDF তৈরি + পাঠক","PDF title":"PDF শিরোনাম","PDF content":"PDF বিষয়বস্তু","Create PDF":"PDF তৈরি করুন","Read PDF":"PDF পড়ুন","Data Analyst (CSV)":"ডেটা বিশ্লেষক (CSV)","Analyse CSV":"CSV বিশ্লেষণ",
"Memory Center (Zero-Loss)":"স্মৃতি কেন্দ্র (জিরো-লস)","Search memory by meaning keywords":"অর্থের কীওয়ার্ড দিয়ে স্মৃতি খুঁজুন","Search memory":"স্মৃতি খুঁজুন","Key":"কী","Value":"মান","Category":"বিভাগ","Save memory":"স্মৃতি সংরক্ষণ","Delete memory?":"স্মৃতি মুছবেন?","No relevant memory":"প্রাসঙ্গিক স্মৃতি নেই",
"Email (SMTP, env credentials)":"ইমেইল (SMTP, env শংসাপত্র)","To":"প্রাপক","Subject":"বিষয়","Body":"মূল লেখা","Test connection":"সংযোগ পরীক্ষা","Send (confirm)":"পাঠান (নিশ্চিত করুন)","Send this email?":"এই ইমেইল পাঠাবেন?","Social draft queue (no fake posting)":"সোশ্যাল খসড়া সারি (ভুয়া পোস্ট নয়)","Platform":"প্ল্যাটফর্ম","Post content":"পোস্টের বিষয়বস্তু","Save draft":"খসড়া সংরক্ষণ","MCP plugins":"MCP প্লাগইন","Server name":"সার্ভারের নাম","Command (e.g. npx)":"কমান্ড (যেমন npx)","Args":"আর্গুমেন্ট","Register MCP server":"MCP সার্ভার নিবন্ধন","No MCP servers registered":"কোনো MCP সার্ভার নিবন্ধিত নেই","List tools":"টুলের তালিকা","Run this MCP server to list tools?":"টুল দেখতে এই MCP সার্ভার চালাবেন?","Configured:":"কনফিগার করা:",
"Setting key (secrets rejected)":"সেটিং কী (গোপন তথ্য প্রত্যাখ্যাত)","Save":"সংরক্ষণ","👥 Admin: invitations & users":"👥 অ্যাডমিন: আমন্ত্রণ ও ব্যবহারকারী","Create invitation token":"আমন্ত্রণ টোকেন তৈরি","List users":"ব্যবহারকারীর তালিকা","🔐 Security matrix & backup":"🔐 নিরাপত্তা ম্যাট্রিক্স ও ব্যাকআপ","Backup database":"ডেটাবেস ব্যাকআপ","Activity logs":"কার্যকলাপ লগ","Invite token (shown once):":"আমন্ত্রণ টোকেন (একবার দেখানো হয়):",
"Error:":"ত্রুটি:","Rescue: is backend running? python -m uvicorn backend.main:app --port 8000":"রেসকিউ: ব্যাকএন্ড চলছে কি? python -m uvicorn backend.main:app --port 8000",
"Voice input not supported in this browser — use Chrome/Edge. Text works.":"এই ব্রাউজারে ভয়েস ইনপুট সমর্থিত নয় — Chrome/Edge ব্যবহার করুন। লেখা কাজ করে।","No reply to read yet":"পড়ার মতো উত্তর এখনো নেই","Voice not supported — use Chrome/Edge or type command.":"ভয়েস সমর্থিত নয় — Chrome/Edge ব্যবহার করুন বা কমান্ড লিখুন।","Sensitive action. Confirm?":"সংবেদনশীল কার্যক্রম। নিশ্চিত করবেন?","Delete contact?":"যোগাযোগ মুছবেন?",
"WORKING":"কাজ করছে (WORKING)","PARTIALLY WORKING":"আংশিক কাজ করছে (PARTIALLY WORKING)","REQUIRES CREDENTIALS":"শংসাপত্র প্রয়োজন (REQUIRES CREDENTIALS)","REQUIRES EXTERNAL SERVER":"বাহ্যিক সার্ভার প্রয়োজন (REQUIRES EXTERNAL SERVER)","PLACEHOLDER":"প্লেসহোল্ডার (PLACEHOLDER)","NOT IMPLEMENTED":"বাস্তবায়িত নয় (NOT IMPLEMENTED)",
"☰ Menu":"☰ মেনু","Agent Center":"এজেন্ট কেন্দ্র","Recent activity":"সাম্প্রতিক কার্যকলাপ","System health":"সিস্টেমের অবস্থা","Execution timeline":"কার্যকর করার সময়রেখা","Show timeline":"সময়রেখা দেখুন","Model":"মডেল","Attach text file":"টেক্সট ফাইল যোগ করুন","Streaming…":"স্ট্রিম হচ্ছে…","Idle":"অপেক্ষমাণ","Running now":"এখন চলছে","No recent tasks":"সাম্প্রতিক কাজ নেই","tasks total":"মোট কাজ","Capabilities":"সক্ষমতা","Live status":"লাইভ অবস্থা","Good morning":"সুপ্রভাত","Good afternoon":"শুভ অপরাহ্ন","Good evening":"শুভ সন্ধ্যা","What does this page do?":"এই পৃষ্ঠা কী করে?","🔎 Search features… (Ctrl+K)":"🔎 ফিচার খুঁজুন… (Ctrl+K)","No feature found — try: hacked, scam, video, emergency":"কোনো ফিচার পাওয়া যায়নি — চেষ্টা করুন: hacked, scam, video, emergency","Popular":"জনপ্রিয়"
};
const BN_PATTERNS=[[/^(\d+) bytes$/,"$1 বাইট"],[/^Ran (\d+) due schedule\(s\)$/,"$1টি বকেয়া সময়সূচী চলেছে"],[/^Created (.+)$/,"তৈরি হয়েছে $1"],[/^Enable high-risk permission (.+)\?$/,"উচ্চ-ঝুঁকির অনুমতি $1 চালু করবেন?"]];

const HI={"Logout":"लॉगआउट","Loading…":"लोड हो रहा है…","Login":"लॉगिन","Welcome back.":"फिर से स्वागत है।","Username":"उपयोगकर्ता नाम","Password (min 8 characters)":"पासवर्ड (कम से कम 8 अक्षर)","Create account":"खाता बनाएं","👋 Create your account (first setup)":"👋 अपना खाता बनाएं (पहला सेटअप)","🔐 Login":"🔐 लॉगिन","First account becomes admin.":"पहला खाता एडमिन बनेगा।","Create free account":"मुफ़्त खाता बनाएं","🆘 Emergency numbers (no login needed)":"🆘 आपातकालीन नंबर (लॉगिन ज़रूरी नहीं)","Send":"भेजें","Ask anything / give a task…":"कुछ भी पूछें / कार्य दें…","Thinking…":"सोच रहा है…","Delete":"हटाएं","Save":"सहेजें","Name":"नाम","Search memory":"स्मृति खोजें","Recent activity":"हाल की गतिविधि","Good morning":"सुप्रभात","Good afternoon":"शुभ दोपहर","Good evening":"शुभ संध्या","Translate":"अनुवाद करें","Text to translate":"अनुवाद के लिए पाठ","Auto detect":"स्वतः पहचान","🌏 Translator Bangla ⇄ English":"🌏 अनुवादक বাংলা · हिन्दी · اردو ⇄ English","Error:":"त्रुटि:"};
const UR={"Logout":"لاگ آؤٹ","Loading…":"لوڈ ہو رہا ہے…","Login":"لاگ ان","Welcome back.":"خوش آمدید۔","Username":"صارف نام","Password (min 8 characters)":"پاس ورڈ (کم از کم 8 حروف)","Create account":"اکاؤنٹ بنائیں","👋 Create your account (first setup)":"👋 اپنا اکاؤنٹ بنائیں (پہلا سیٹ اپ)","🔐 Login":"🔐 لاگ ان","First account becomes admin.":"پہلا اکاؤنٹ ایڈمن بنے گا۔","Create free account":"مفت اکاؤنٹ بنائیں","🆘 Emergency numbers (no login needed)":"🆘 ایمرجنسی نمبر (لاگ ان ضروری نہیں)","Send":"بھیجیں","Ask anything / give a task…":"کچھ بھی پوچھیں / کام دیں…","Thinking…":"سوچ رہا ہے…","Delete":"حذف کریں","Save":"محفوظ کریں","Name":"نام","Search memory":"یادداشت تلاش کریں","Recent activity":"حالیہ سرگرمی","Good morning":"صبح بخیر","Good afternoon":"دوپہر بخیر","Good evening":"شام بخیر","Translate":"ترجمہ کریں","Text to translate":"ترجمے کے لیے متن","Auto detect":"خودکار شناخت","🌏 Translator Bangla ⇄ English":"🌏 مترجم বাংলা · हिन्दी · اردو ⇄ English","Error:":"خرابی:"};
const DICTS={bn:BN,hi:{...I18N.hi,...HI},ur:{...I18N.ur,...UR}};const LANGS=["en","bn","hi","ur"];const LANG_LABEL={en:"English",bn:"বাংলা",hi:"हिन्दी",ur:"اردو"};
function nextLang(){return LANGS[(LANGS.indexOf(LANG)+1)%LANGS.length]}
function applyLang(){document.documentElement.lang=LANG;document.documentElement.dir=LANG==="ur"?"rtl":"ltr";const b=$("langBtn");if(b)b.textContent="🌐 "+LANG_LABEL[LANG]+" → "+LANG_LABEL[nextLang()]}function t(s){const D=DICTS[LANG];if(!D||typeof s!=="string")return s;const k=s.trim();if(D[k])return s.replace(k,D[k]);if(LANG==="bn"){for(const[re,rep]of BN_PATTERNS){if(re.test(k))return k.replace(re,rep)}}return s}
let _translating=false;
function translateDOM(root){if(!DICTS[LANG]||_translating)return;_translating=true;try{const w=document.createTreeWalker(root||document.body,NodeFilter.SHOW_TEXT);const nodes=[];while(w.nextNode())nodes.push(w.currentNode);for(const n of nodes){if(n.parentElement&&["SCRIPT","STYLE","PRE","CODE","TEXTAREA"].includes(n.parentElement.tagName))continue;const v=t(n.nodeValue);if(v!==n.nodeValue)n.nodeValue=v}document.querySelectorAll("[placeholder]").forEach(e=>{e.placeholder=t(e.placeholder)});document.querySelectorAll("[title]").forEach(e=>{e.title=t(e.title)})}finally{_translating=false}}
new MutationObserver(()=>{if(DICTS[LANG])translateDOM()}).observe(document.documentElement,{childList:true,subtree:true});

async function toggleLang(){LANG=nextLang();localStorage.setItem("alr_lang",LANG);applyLang();try{await api("/api/prefs/language","POST",{language:LANG})}catch(e){}nav();render()}const $=id=>document.getElementById(id);
const esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
function csrf(){const m=document.cookie.match(/alr_csrf=([^;]+)/);return m?decodeURIComponent(m[1]):""}
async function api(p,m="GET",b){const r=await fetch(p,{method:m,headers:{"Content-Type":"application/json","X-CSRF-Token":csrf()},body:b?JSON.stringify(b):undefined});const d=await r.json().catch(()=>({}));if(r.status===401&&!p.startsWith("/api/auth/")&&p!=="/api/emergency/contacts"){showAuth();throw new Error("Login required")}if(!r.ok)throw new Error(d.detail||r.status);return d}
async function showAuth(forceMode){let st={};try{st=await (await fetch("/api/auth/status")).json()}catch(e){}
 if(st.authenticated){CURRENT_USER=st.user;$("who").textContent="👤 "+st.user.username;$("logoutBtn").classList.remove("hidden");try{const pf=await api("/api/prefs/language");if(pf.language&&LANGS.includes(pf.language)){LANG=pf.language;localStorage.setItem("alr_lang",LANG);applyLang()}}catch(e){}return true}
 $("nav").innerHTML="";const _q=new URLSearchParams(location.search);const setup=forceMode?forceMode==="register":(_q.get("login")==="1"?false:true);
 $("main").innerHTML=`<div class="card authCard"><h2>${setup?"👋 ফ্রি অ্যাকাউন্ট খুলুন · Create free account":"🔐 লগইন · Login"}</h2>
 <div role="tablist" aria-label="Signup or login" style="display:flex;gap:8px;margin:12px 0"><button class="${setup?"act":"ghost"}" style="flex:1;padding:14px;font-size:16px" data-act="authTab" data-arg="register" aria-selected="${setup}">🆕 নতুন অ্যাকাউন্ট · Sign up</button><button class="${setup?"ghost":"act"}" style="flex:1;padding:14px;font-size:16px" data-act="authTab" data-arg="login" aria-selected="${!setup}">🔐 লগইন · Login</button></div>
 <p class=mut>${setup?"2 months early access free. Card lagbe na, auto charge hobe na. Username + password only — email optional.":"Welcome back. Abar shagotom."}</p>
 <input id=au placeholder="Username" autocomplete="username"><input id=ap type=password placeholder="Password (min 8 characters)" autocomplete="${setup?"new-password":"current-password"}">${setup?'<input id=ae type=email placeholder="Email (optional)" autocomplete="email">':""}
 <button class=act data-act="doAuth" data-arg="${setup}">${setup?"Create free account":"Login"}</button>
 ${setup?'<details><summary>Have an invitation token?</summary><input id=ainv placeholder="Invitation token (optional)"></details>':""}
 <div id=oauthBtns></div><pre id=aout></pre><p><button class="ghost emergencyBtn" data-act="go" data-arg="Emergency">🆘 Emergency numbers (no login needed)</button></p></div>`;document.querySelectorAll(".authCard input").forEach(i=>i.addEventListener("keydown",e=>{if(e.key==="Enter"){e.preventDefault();doAuth(setup)}}));loadOAuthButtons();return false}
async function loadOAuthButtons(){try{const d=await (await fetch("/api/auth/oauth/status")).json();const el=$("oauthBtns");if(!el)return;const btns=Object.values(d.providers).filter(x=>x.configured).map(x=>`<a class=ghost href="${x.start_url}" style="display:inline-block;margin:4px;padding:8px 14px">Continue with ${esc(x.name)}</a>`).join("");el.innerHTML=btns?`<p class=mut>— or —</p>${btns}`:""}catch(e){}}
async function doAuth(setupArg){const setup=setupArg===true||setupArg==="true";const uname=$("au").value.trim(),pw=$("ap").value;if(!uname||pw.length<8){if($("aout"))$("aout").textContent=!uname?"Enter a username.":"Password must be at least 8 characters.";return}try{await api(setup?"/api/auth/register":"/api/auth/login","POST",{username:uname,email:($("ae")?$("ae").value:""),password:pw,invite_token:($("ainv")?$("ainv").value:"")});page=(function(){try{return sessionStorage.getItem("alr_task")?"Chat":"Dashboard"}catch(e){return "Dashboard"}})();history.replaceState(null,"","/");await showAuth();nav();render();translateDOM()}catch(e){if(setup&&/already exists|already registered/i.test(e.message)){try{await api("/api/auth/login","POST",{username:uname,password:pw});page=(function(){try{return sessionStorage.getItem("alr_task")?"Chat":"Dashboard"}catch(e){return "Dashboard"}})();history.replaceState(null,"","/");await showAuth();nav();render();translateDOM();return}catch(e2){await showAuth("login");if($("au"))$("au").value=uname;if($("aout"))$("aout").textContent="Account already exists. Enter your correct password and tap Login.";return}}if($("aout"))$("aout").textContent=e.message}}
async function logout(){try{await api("/api/auth/logout","POST",{})}catch(e){}location.reload()}
const ICONS={Emergency:"🆘",Recovery:"🛟",Safety:"🛡",Dashboard:"⌂",Chat:"💬",Research:"🔎",Agents:"🤖",Tasks:"✓",Skills:"✦",Models:"🧠",Automation:"⚙",Browser:"🌐",Builder:"🛠",Studio:"🎨",Files:"🗂",Memory:"💾",Integrations:"🔌",Tools:"🧰",Help:"❓",Settings:"⚙"};
const MAIN_PAGES=["Emergency","Recovery","Safety","Dashboard","Chat","Research","Agents","Tasks","Skills","Studio","Files","Memory","Tools","Help","Settings"];
const ADV_PAGES=["Models","Automation","Browser","Builder","Integrations"];
let _advForce=null,_advLastPage=null;
function navBtn(p){return `<button class="${p==page?'on':''}" data-act="go" data-arg="${esc(p)}" aria-current="${p==page?'page':'false'}" title="${esc(tr(p))}"><span class="navIcon" aria-hidden="true">${ICONS[p]||"•"}</span><span class="navLabel">${tr(p)}</span></button>`}
function toggleAdv(){const open=_advForce!==null?_advForce:(localStorage.getItem("alr_adv")==="1"||ADV_PAGES.includes(page));_advForce=!open;try{localStorage.setItem("alr_adv",_advForce?"1":"0")}catch(e){}nav()}
function nav(){if(page!==_advLastPage){_advLastPage=page;_advForce=null}let stored="0";try{stored=localStorage.getItem("alr_adv")}catch(e){}const open=_advForce!==null?_advForce:(stored==="1"||ADV_PAGES.includes(page));$("nav").innerHTML=MAIN_PAGES.map(navBtn).join("")+`<button data-act="toggleAdv" aria-expanded="${open}" title="${esc(tr("Advanced"))}"><span class="navIcon" aria-hidden="true">⚙</span><span class="navLabel">${tr("Advanced")} ${open?"▾":"▸"}</span></button>`+(open?`<div class="navAdvGroup">${ADV_PAGES.map(navBtn).join("")}</div>`:"")}
function toggleSidebar(){document.body.classList.toggle("collapsed");localStorage.setItem("alr_sidebar",document.body.classList.contains("collapsed")?"1":"0")}
function toast(msg,kind){const t=document.createElement("div");t.className="toast"+(kind?" "+kind:"");t.setAttribute("role","status");t.textContent=msg;$("toasts").appendChild(t);setTimeout(()=>t.remove(),4200)}
/*READABLE-CORE-START*/
function readableHTML(v){if(v===null||v===undefined||v==="")return '<span class=mut>—</span>';if(typeof v==="boolean")return v?"✅ Yes":"No";if(typeof v!=="object")return esc(String(v));if(Array.isArray(v)){if(!v.length)return '<span class=mut>None</span>';return "<ul class=readList>"+v.map(x=>"<li>"+readableHTML(x)+"</li>").join("")+"</ul>"}const ks=Object.keys(v);if(!ks.length)return '<span class=mut>None</span>';return "<dl class=readDl>"+ks.map(k=>"<dt>"+esc(k.replace(/_/g," "))+"</dt><dd>"+readableHTML(v[k])+"</dd>").join("")+"</dl>"}
function skillsReport(sk){if(!sk)return "";const total=sk.total_ready||13;const have=sk.installed_total!=null?sk.installed_total:((sk.added||[]).length+(sk.already_had||[]).length);return `Ready skills: ${have}/${total} in your library (${(sk.added||[]).length} newly added${(sk.already_had||[]).length?`, ${sk.already_had.length} already had`:""})`}
function linksHTML(links){const ok=(links||[]).filter(l=>l&&/^https?:\/\//i.test(l.href||""));if(!ok.length)return '<p class=mut>No links found on this page.</p>';return `<h3>Links (${ok.length})</h3><ul class=readList>`+ok.map(l=>`<li><a href="${esc(l.href)}" target="_blank" rel="noopener noreferrer">${esc(l.text||l.href)}</a> <span class=mut>${esc(l.href)}</span></li>`).join("")+"</ul>"}
/*READABLE-CORE-END*/
function busy(el,label,hint){if(!el)return()=>{};const t0=Date.now();const draw=()=>{const sec=Math.floor((Date.now()-t0)/1000);el.innerHTML=`<p class=busyLine role=status aria-live=polite><span class=spin></span> <b>${esc(label)}</b> · ${sec}s elapsed${hint?`<br><span class=mut>${esc(hint)}</span>`:""}${sec>=20?'<br><span class=mut>Still working — free AI can be slow. Keep this tab open.</span>':""}</p>`};draw();const iv=setInterval(draw,1000);return()=>clearInterval(iv)}
let _codeStore=[];
function mdSafe(text){_codeStore=[];let h=esc(text||"");
 h=h.replace(/```(\w*)\n?([\s\S]*?)```/g,(m,lang,c)=>{const i=_codeStore.push(c.replace(/&amp;/g,"&").replace(/&lt;/g,"<").replace(/&gt;/g,">").replace(/&quot;/g,'"').replace(/&#39;/g,"'"))-1;return `<div class=codeBlock><div class=codeHead><span>${esc(lang||"code")}</span><button class=ghost data-act="copyCode" data-arg="${i}">Copy</button></div><pre><code class="lang-${esc(lang||"text")}">${c}</code></pre></div>`});
 h=h.replace(/`([^`]+)`/g,"<code>$1</code>");h=h.replace(/\*\*([^*]+)\*\*/g,"<b>$1</b>");h=h.replace(/(^|[\s(])\*([^\s*](?:[^\n*]*[^\s*])?)\*(?=$|[\s.,;:!?)\]])/gm,"$1<i>$2</i>");h=h.replace(/\*\*/g,"");
 h=h.replace(/^### (.+)$/gm,"<h4>$1</h4>").replace(/^## (.+)$/gm,"<h3>$1</h3>").replace(/^# (.+)$/gm,"<h3>$1</h3>");
 h=h.replace(/^[-*] (.+)$/gm,"<li>$1</li>").replace(/(<li>[\s\S]*?<\/li>)(?![\s\S]*<li>)/,"<ul>$1</ul>");
 h=h.replace(/\[([^\]]+)\]\((https?:[^)\s]+)\)/g,'<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>');
 return h.replace(/\n/g,"<br>")}
function copyCode(i){navigator.clipboard&&navigator.clipboard.writeText(_codeStore[i]||"");toast("Code copied")}
function copyMsg(id){const el=document.querySelector(`[data-mid="${id}"] .msgBody`);if(el&&navigator.clipboard)navigator.clipboard.writeText(el.innerText);toast("Copied")}
function go(p){if(p!=="Chat")voiceStopAll();page=p;document.body.classList.remove("navOpen");nav();render();const m=$("main");m.classList.remove("pageIn");void m.offsetWidth;m.classList.add("pageIn")}
function toggleNav(){document.body.classList.toggle("navOpen")}

function fmtTime(v){if(!v)return"";const d=new Date(v);if(isNaN(d))return String(v);try{return d.toLocaleString("en-GB",{timeZone:"Asia/Dhaka",day:"2-digit",month:"short",year:"numeric",hour:"numeric",minute:"2-digit",hour12:true})+" (Dhaka)"}catch(e){return d.toLocaleString()}}
function greeting(){let h;try{h=Number(new Intl.DateTimeFormat("en-GB",{timeZone:"Asia/Dhaka",hour:"numeric",hour12:false}).format(new Date()))%24}catch(e){h=new Date().getHours()}const g=h<5?"Good night":h<12?"Good morning":h<17?"Good afternoon":"Good evening";const who=($("who").textContent||"").replace("👤 ","").trim();return g+(who?", "+who:"")}
function agentCard(a){const c=a.task_counts||{};return `<div class="card agentCard"><div class=agentHead><span class=agentAvatar>🤖</span><div><h3>${esc(a.name)}</h3><span class="statusDot ${a.status==="running"?"on":""}"></span> ${a.status==="running"?"Running now":"Idle"}</div></div>
<p class=mut><b>Capabilities:</b> ${esc((a.skills||[]).join(", "))}</p>
<div class=agentStats><span>✓ ${c.completed||0}</span><span>▶ ${c.running||0}</span><span>⏳ ${c.pending||0}</span><span>✗ ${c.failed||0}</span><span>${a.total_tasks||0} tasks total</span></div>
${(a.recent_tasks||[]).length?a.recent_tasks.map(t=>`<p class=agentTask>${esc(t.title)} — <b>${esc(t.status)}</b> ${t.progress}%</p>`).join(""):'<p class=mut>No recent tasks</p>'}
<button class=act data-act="go" data-arg="Tasks">Assign via Task</button></div>`}
function timelineHTML(events){return `<div class=timeline>${events.map(e=>`<div class="tlEvent ${esc(e.state)}"><span class=tlDot></span><div><b>${esc(e.label)}</b> ${e.at?`<span class=mut>· ${esc(fmtTime(e.at))}</span>`:""}<br><span class=mut>${esc(e.detail||"")}</span></div></div>`).join("")}</div>`}
async function showTimeline(id){const el=$("tl-"+id);el.innerHTML="<span class=spin></span> Loading…";try{const d=await api(`/api/tasks/${id}/timeline`);el.innerHTML="<h3>Execution timeline</h3>"+timelineHTML(d.events)}catch(e){el.textContent="Error: "+e.message}}
async function render(){const m=$("main");m.innerHTML="<div class=card aria-busy=true><span class=spin></span> Loading…<div class=skeleton></div><div class=skeleton></div><div class=skeleton></div></div>";
 try{
  const h=await api("/api/health");const pr=h.provider||{};$("ollama").textContent=(pr.usable_now||(h.ollama.models&&h.ollama.models.length)?"🟢 AI ready — Banglay likhun":"🟡 AI ekhon busy — ektu pore abar try korun");
  if(page=="Emergency"){const d=await api("/api/emergency/resources");let contacts=[];let authed=false;
   try{contacts=(await api("/api/emergency/contacts")).contacts;authed=true}catch(e){}
   m.innerHTML=`<div class="card emergencyCard"><h2>🆘 Emergency — ${esc(d.country)}</h2>
   <p><b>${esc(d.disclaimer)}</b></p>
   ${d.resources.map(r=>`<p><a href="${esc(r.tel)}" class="emergencyLink">📞 ${esc(r.number)} — ${esc(r.name)}<br><small>${esc(r.hours)} · ${esc(r.cost)}</small></a></p>`).join("")}
   <p class=mut>Last verified: ${esc(d.last_verified)} · Sources: ${d.sources.map(x=>`<a href="${esc(x)}" target="_blank" rel="noopener noreferrer">${esc(x)}</a>`).join(" · ")}</p></div>
   <div class=card><h2>💙 Crisis support</h2>${d.crisis_support.map(x=>`<p>${esc(x)}</p>`).join("")}</div>
   <div class=card><h2>⛑ First aid (general information only)</h2>${d.first_aid_general.map(x=>`<p>• ${esc(x)}</p>`).join("")}</div>
   <div class=card><h2>👨‍👩‍👧 My emergency contacts</h2>
   ${contacts.map(c=>`<p><b>${esc(c.name)}</b> ${esc(c.relation)} — <a href="tel:${esc(c.phone)}">📞 ${esc(c.phone)}</a> <button class=ghost data-act="delContact" data-arg="${esc(c.id)}">Delete</button></p>`).join("")||(authed?"<p class=mut>No contacts saved yet — add one below.</p>":"<p class=mut>Login to save your own contacts.</p>")}
   <p id=ecStatus class=mut role=status></p>
   ${authed?'<input id=ecn placeholder="Name"><input id=ecp placeholder="Phone +880..."><input id=ecr placeholder="Relation"><button class=act data-act="addContact">Save contact</button>':"<p class=mut>Login to save your own emergency contacts.</p>"}</div>`}
  if(page=="Recovery"){const d=await api("/api/v115/recovery/platforms");
   m.innerHTML=`<div class="card emergencyCard"><h2>🛟 Account Recovery Assistant</h2>
   <p><b>${esc(d.promise)}</b></p>
   ${d.never_share.map(x=>`<p>⛔ ${esc(x)}</p>`).join("")}
   <h3>🚩 Scam red flags</h3>${d.scam_red_flags.map(x=>`<p>• ${esc(x)}</p>`).join("")}</div>
   <div class="grid agentGrid">${d.platforms.map(x=>`<div class="card agentCard"><h3>${esc(x.icon)} ${esc(x.name)}</h3>
   <p class=mut>${esc(x.summary)}</p><p>Checklist: <b>${x.progress.completed}/${x.progress.total}</b> done</p>
   <button class=act data-act="recOpen" data-arg="${esc(x.id)}">Open guided recovery</button></div>`).join("")}</div>
   <div id="recGuide"></div>`}
  if(page=="Safety"){const cl=await api("/api/v115/safety/checklist");const docs=await api("/api/v115/safety/documents");const vn=await api("/api/v115/safety/voice-notes");let contacts=[];try{contacts=(await api("/api/emergency/contacts")).contacts}catch(e){}
   m.innerHTML=`<div class="card emergencyCard"><h2>🚨 Emergency (Bangladesh)</h2>
   <p><a href="tel:999" class="emergencyLink">📞 Call 999 — national emergency</a></p>
   <p class=mut>This app NEVER calls automatically. Tap only if you decide to call.</p>
   <input id=emsit autocomplete="off" value="" placeholder="Situation e.g. fire / accident / someone is ill"><input id=emloc autocomplete="off" value="" placeholder="Location / landmark (optional) — e.g. Mirpur 10, Dhaka">
   <button class=act data-act="emDraft">Make emergency message draft</button><div id=emout></div></div>
   <div class="card"><h2>🕵 Scam / phishing checker (free, local)</h2>
   <textarea id=scamText autocomplete="off" placeholder="Paste the suspicious message or link here"></textarea>
   <button class=act data-act="scamCheck">Check</button><div id=scamOut></div></div>
   <div class="card"><h2>🔑 Password strength (browser-ei check, server-e jay na)</h2>
   <input id=pwTest type="password" autocomplete="new-password" value="" placeholder="Type a password pattern to test">
   <button class=act data-act="pwCheck">Check strength</button><div id=pwOut></div></div>
   <div class="card"><h2>🛡 Digital safety checklist (${cl.progress.completed}/${cl.progress.total})</h2>
   ${cl.items.map(i=>`<p><label><input type="checkbox" ${cl.progress.done.includes(i.id)?"checked":""} data-act="safetyToggle" data-arg="${esc(i.id)}"> ${esc(i.label)}</label></p>`).join("")}</div>
   <div class="card"><h2>👨‍👩‍👧 Emergency contacts</h2>
   ${contacts.map(c=>`<p><b>${esc(c.name)}</b> ${esc(c.relation)} — <a href="tel:${esc(c.phone)}">📞 ${esc(c.phone)}</a></p>`).join("")||"<p class=mut>None saved yet — add on the Emergency page.</p>"}</div>
   <div class="card"><h2>🪪 Document expiry reminders</h2><p class=mut>${esc(docs.note)}</p>
   ${docs.documents.map(d=>`<p><b>${esc(d.name)}</b> (${esc(d.doc_type)}) expires ${esc(d.expiry_date)} — ${d.days_left} days left · <b>${esc(d.status)}</b> <button class=ghost data-act="docDel" data-arg="${esc(d.id)}">Delete</button></p>`).join("")||"<p class=mut>No documents yet.</p>"}
   <input id=docName placeholder="Name e.g. Passport"><input id=docType placeholder="Type e.g. passport/NID/license"><input id=docDate type="date"><input id=docRemind type="number" value="30" title="Remind days before">
   <button class=act data-act="docAdd">Add expiry reminder</button></div>
   <div class="card"><h2>🔊 ${esc(vn.title)}</h2>
   ${vn.options.map(o=>`<h3>${esc(o.name)}</h3><p>${esc(o.detail)}</p>${o.steps.map(x=>`<p>• ${esc(x)}</p>`).join("")}`).join("")}
   <p class=mut>${esc(vn.honest_limit)}</p>
   <button class=act data-act="bnVoiceTest">Test Bangla voice</button></div>`}
  if(page=="Dashboard"){const d=await api("/api/dashboard");let wiz="";const _hasActivity=((d.recent_tasks||[]).length>0)||((d.logs||[]).length>0)||Object.values(d.tasks||{}).reduce((a,b)=>a+(Number(b)||0),0)>0;const _isOwner=!!(CURRENT_USER&&(CURRENT_USER.username==="vendaje"||CURRENT_USER.role==="admin"||CURRENT_USER.is_admin));let _wizDismissed=false;try{_wizDismissed=localStorage.getItem("alr_wiz_dismissed_"+((CURRENT_USER&&CURRENT_USER.username)||""))==="1"}catch(e){}try{const st=await api("/api/v113/setup-status");if(!st.setup_complete&&!_hasActivity&&!_isOwner&&!_wizDismissed){wiz=`<div class="card wizard"><h2>🧭 First-run setup (${esc(st.badge)})</h2><p class=mut>One-time checklist — nothing is downloaded or run without you.</p>${st.steps.map(x=>`<p>${x.done?"✅":"⬜"} <b>${esc(x.label)}</b><br><span class=mut>${esc(x.detail)}</span></p>`).join("")}${(st.ollama.available||st.real_ai_available)?"":`<p><a href="${esc(st.guidance.ollama_download)}" target="_blank" rel="noopener">Download Ollama (free)</a> · then run: <code>${esc(st.guidance.pull_command)}</code></p>`}<button class=act data-act="setupDone">${st.all_steps_done?"Finish setup":"Finish setup anyway"}</button> <button class=ghost data-act="setupRecheck">Re-check</button> <button class=ghost data-act="setupDismiss">Dismiss</button></div>`}}catch(e){}
   m.innerHTML=`${wiz}<div class="card"><h2>আজ কী করতে চান?</h2><div class=quick><button data-act="taskGo" data-arg="cv">📄 CV বানাই</button><button data-act="taskGo" data-arg="study">📚 পড়াশোনা</button><button data-act="taskGo" data-arg="scam">🛡 প্রতারণা যাচাই</button><button data-act="taskGo" data-arg="job">💼 চাকরি / ফ্রিল্যান্সিং</button><button data-act="go" data-arg="Research">🔎 গবেষণা</button></div><p class=mut>একটা বেছে নিন — সহজ বাংলায় শুরু হবে। OTP/PIN/password কখনো paste করবেন না।</p>${(d.recent_tasks||[]).length?`<p class=mut>চলমান কাজ: ${esc(d.recent_tasks[0].title)} — <button class=ghost data-act="go" data-arg="Tasks">Continue</button></p>`:""}</div><div class="card hero"><h2>${esc(greeting())} 👋</h2><p class=mut>${h.real_ai_available?"Real AI connected — ask, plan, research, build.":"Fallback mode — no free AI model is reachable right now. Check the Models page."}</p><div class=quick><button data-act="go" data-arg="Chat">💬 Ask AI</button><button data-act="go" data-arg="Tasks">✓ New task</button><button data-act="go" data-arg="Research">🔎 Research</button><button data-act="go" data-arg="Builder">🛠 Build</button><button data-act="go" data-arg="Studio">🎨 Studio</button><button data-act="go" data-arg="Memory">💾 Memory</button></div></div>
   <div class="card liveBar"><b>Live status</b> <span class="${h.real_ai_available?"ok":"bad"}">● ${h.real_ai_available?"Real AI available":"Fallback (not real AI)"}</span><span class=mut>${h.provider&&h.provider.usable_now?"🟢 AI ready — Banglay likhun":"🟡 AI ekhon busy — ektu pore abar try korun"} · Open registration</span></div>
   <div class=help>👋 <b>Beginner help:</b> Chat = ask AI · Tasks = give work · Studio = make image/video · Builder = website/app · Automation = permissions. Sensitive actions always ask you first. Local art is labelled honestly (not AI diffusion).</div>
   <div class=grid>${["pending","running","completed","failed"].map(x=>`<div class="card statCard ${x}"><div class=mut>${x} tasks</div><div class=big>${d.tasks[x]}</div></div>`).join("")}</div>
   <div class=card><h2>Agent Center</h2><div class="grid agentGrid">${d.agents.map(agentCard).join("")}</div></div>
   <div class=card><h2>Recent tasks</h2>${d.recent_tasks.map(t=>`<p>${esc(t.title)} — <b>${t.status}</b> ${t.progress}% <span class=mut>${esc(t.agent)} · ${esc(fmtTime(t.updated||t.created))}</span></p>`).join("")||'<div class=empty>No tasks yet — create your first task.</div>'}</div>
   <div class=card><h2>Recent activity</h2>${d.logs.length?timelineHTML(d.logs.map(l=>({label:l.event,at:l.created,state:"done",detail:l.detail}))):'<div class=empty>No activity yet</div>'}</div>
   <div class=card><h2>System health</h2><p>${h.real_ai_available?'<span class=ok>● Real AI available</span>':'<span class=bad>● Fallback (not real AI)</span>'} · ${h.provider&&h.provider.usable_now?"🟢 AI ready — Banglay likhun":"🟡 AI ekhon busy — ektu pore abar try korun"}</p><p class=mut>Open registration · AI ready na hole honest fallback dekhabe — vul kore real AI bolbe na.</p></div>`}
  if(page=="Chat"){await renderChat(m)}
  if(page=="Research"){const d=await api("/api/research");
   m.innerHTML=`<div class=card><h2>Research Workspace</h2><input id=url placeholder="https://example.com"><button class=act data-act="fetchUrl">Fetch page text</button><div id=out></div>
   <h3>Deep research (web search + source soho uttor)</h3><input id=dq placeholder="Research question"><button class=act data-act="deepRes">Deep research</button><div id=dout></div><input id=rt placeholder="Research title"><textarea id=rn placeholder="Notes"></textarea><button class=act data-act="saveRes">Save note</button>
   ${d.research.map(r=>`<p><b>${esc(r.title)}</b><br>${esc(r.notes)} <span class=mut>${esc(r.source)}</span></p>`).join("")}</div>`}
  if(page=="Agents"){const d=await api("/api/agents");
   m.innerHTML=`<div class=card><h2>✨ AI Agents Gallery</h2><p class=mut>Pick a preset, type your message, run — free provider chain, honest fallback if busy.</p><div id=gal>Loading…</div><input id=galMsg placeholder="Your message for the selected agent"><div id=galOut></div></div>
   <div class=card><h2>Agent Center</h2><p class=mut>Real status from your tasks — no fabricated activity.</p><input id=goal placeholder="Goal for parallel agents"><button class=act data-act="swarm">Run agents in parallel</button><pre id=sout></pre></div>
   <div class=card><h2>v8 Multi-Agent Orchestrator</h2><p class=mut>Planner → agents with dependencies → shared context → self-verification. Sensitive actions need confirmation and are only drafted.</p><input id=v8goal placeholder="Complex goal, e.g. Research a business idea and create a business plan"><button class=ghost data-act="v8Plan">Preview plan</button><button class=act data-act="v8Run">Run orchestrated</button><div id=v8out></div></div>
   <div class="grid agentGrid">${d.agents.map(agentCard).join("")}</div>`;loadGallery()}
  if(page=="Tasks"){const d=await api("/api/tasks");
   m.innerHTML=`<div class=card><h2>Task Manager</h2><input id=tt placeholder="Task title"><textarea id=td placeholder="Description"></textarea>
   <button class=act data-act="createTask">Create + auto-plan</button><pre id=out></pre><h3>Daily / weekly planner</h3><button class=ghost data-act="plannerOverview">Show today + week</button><pre id=pout></pre></div>
   ${d.tasks.length?"":'<div class="card empty">No tasks yet — create your first task above.</div>'}${d.tasks.map(t=>`<div class=card><b>${esc(t.title)}</b> — ${t.status} ${t.progress}% <span class=mut>agent: ${t.agent}</span>
   <p>${esc(t.description)}</p><pre>${esc(t.output)}</pre>
   <button class=act data-act="runTask" data-arg="${esc(t.id)}">▶ Run (Rescue Mode)</button>
   <button class=ghost data-act="delTask" data-arg="${esc(t.id)}">Delete</button><button class=ghost data-act="showTimeline" data-arg="${esc(t.id)}">Show timeline</button><div id="taskOut-${esc(t.id)}"></div><div id="tl-${esc(t.id)}"></div></div>`).join("")}`}
  if(page=="Skills"){const d=await api("/api/skills");
   m.innerHTML=`<div class=card><h2>✦ Ready skills — one click add</h2><p class=mut>13 free ready skills: website builder, WhatsApp reply, Hindi-Urdu translator, CV, invoice, study plan, scam check and more. Added active, run them below.</p><button class=act data-act="installSkills">Add all ready skills</button><div id=skillCat>Loading…</div></div><div class=card><h2>Skills Library</h2><input id=sn placeholder="Skill name"><input id=sd placeholder="Description">
   <select id=sp><option>read</option><option>write</option><option>browser</option><option>execute</option></select>
   <textarea id=ss placeholder="Steps (tested before activation; dangerous commands rejected)"></textarea>
   <button class=act data-act="createSkill">Create draft</button></div>
   ${d.skills.length?"":'<div class="card empty">No skills yet — add all ready skills above.</div>'}${d.skills.map(s=>`<div class=card><b>${esc(s.name)}</b> — ${s.status} <span class=mut>${s.permissions}</span><p>${esc(s.description)}</p>
   <textarea id="skillIn-${esc(s.id)}" placeholder="Your input for this skill — e.g. text to translate, business name, customer message"></textarea><button class=act data-act="testSkill" data-arg="${esc(s.id)}">Test + activate</button><button class=ghost data-act="runSkill" data-arg="${esc(s.id)}">Run skill</button><button class=ghost data-act="delSkill" data-arg="${esc(s.id)}">Delete</button><div id="skillOut-${esc(s.id)}"></div></div>`).join("")}`;loadSkillCatalog()}
  if(page=="Models"){const d=await api("/api/models");
   m.innerHTML=`<div class=card><h2>AI Provider Status</h2>${d.real_ai_available?"":'<p class=bad><b>No real AI provider is available. Chat replies are honest fallback, not real AI. Free cloud models are busy or unreachable — wait a minute and retry.</b></p>'}<div class=grid>${(d.providers||[]).filter(pv=>pv.real_ai).map(pv=>`<div class=card><h3>${esc(pv.name)}</h3><p><span class="badge">${esc(pv.classification)}</span></p><p>Status: <b>${esc(pv.status)}</b></p><p>Model: ${esc(pv.model||"none")}</p><p>Scope: ${esc(pv.scope)}</p><p>Real AI: ${pv.real_ai?"Yes":"No — fallback replies (not real AI)"}</p><p class=mut>Last health check: ${esc(fmtTime(pv.last_checked))}</p><p class=mut>Instructions: ${esc(pv.instructions)}</p></div>`).join("")}</div></div><div class=card><h2>Model Manager (Smart Brain)</h2>${d.models&&d.models.length?`<p>Local Ollama models: ${esc(d.models.join(", "))}</p>`:"<p class=mut>Cloud AI is the default — nothing to install.</p>"}
   <p class=mut>Only models that work right now are shown. Free cloud models need no key or card.</p></div>`}
  if(page=="Automation"){const d=await api("/api/schedules");
   m.innerHTML=`<div class=card><h2>⚡ Automation templates (one-click)</h2><p class=mut>Daily summary, email draft, social post pack — free AI.</p><select id=tplSel><option value="daily-summary">🌅 Daily summary</option><option value="email-draft">✉️ Email draft</option><option value="social-pack">📱 Social post pack</option></select><textarea id=tplIn placeholder="Your notes / purpose / topic"></textarea><button class=act data-act="tplRun">Run template</button><div id=tplOut></div></div>
   <div class=card><h2>Automation Center / Scheduler</h2><input id=st placeholder="Title"><input id=sa placeholder="Action">
   <input id=sr type="datetime-local"><button class=act data-act="createSched">Schedule</button>
   <button class=ghost data-act="runDue">Run due now</button><pre id=out></pre>
   ${d.schedules.map(s=>`<p>${esc(s.title)} — ${esc(s.run_at)} — <b>${s.status}</b></p>`).join("")}</div>
   <div class=card><h2>Permissions (explicit control)</h2><div id=perms>Loading…</div></div>
   <div class=card><h2>Computer control (allowlist only)</h2><select id=cc><option>echo</option><option>list_workspace</option><option>disk_free</option><option>python_version</option><option>date</option><option>system_info</option></select><input id=ca placeholder="args (echo)"><button class=act data-act="compRun" data-arg="true">Dry-run</button><button class=ghost data-act="compRun" data-arg="false">Execute (confirm)</button><div id=cout></div></div>
   <div class=card><h2>v9 Workflows (safe actions only)</h2><p class=mut>Allowlisted local steps: create task, log, memory, research note, plan. Sensitive/external actions are rejected.</p><input id=wfn placeholder="Workflow name"><input id=wft placeholder="Task title step"><button class=act data-act="wfCreate">Create workflow</button><button class=ghost data-act="wfList">List + history</button><button class=ghost data-act="sysHealth">System health</button><div id=wfout></div></div>
   <div class=card><h2>Background scheduler</h2><button class=act data-act="schedBg" data-arg="start">Start</button><button class=ghost data-act="schedBg" data-arg="stop">Stop</button><button class=ghost data-act="schedBg" data-arg="status">Status</button><div id=bout></div></div>`;loadPerms()}
  if(page=="Browser"){const d=await api("/api/browser/status");
   m.innerHTML=`<div class=card><h2>Browser — website pore ana</h2><p>${d.playwright_installed?"<b>Chalu ache</b> — link dile website pore text/link ana jabe.":"<b>Ei feature ekhon server-e chalu nai</b> — link paste kore Chat/Research-e jiggesh korun."}</p>
   <input id=burl placeholder="https://example.com"><label><input type=checkbox id=bshot class="autoW"> Screenshot</label><button class=act data-act="browserExtract">Open + extract text/links</button><div id=bout2></div></div>`}
  if(page=="Builder"){const d=await api("/api/builder/templates");const sites=await api("/api/builder/sites");
   m.innerHTML=`<div class=card><h2>🛠 Smart Builder — build in one click</h2><p class=mut>Name + description দিলেই complete website (hero, services, about, contact, SEO) + chaile 13 ready skills add kora jabe (age jiggesh korbe)। Free.</p><input id=sbname placeholder="Business / site name"><textarea id=sbdesc placeholder="What do you do? e.g. Home cleaning service in Dhaka, deep clean and regular clean"></textarea><select id=sbtpl><option value="business">Business</option><option value="cleaning">Cleaning company</option><option value="dental">Dental clinic</option><option value="shop">Small shop</option><option value="restaurant">Restaurant</option><option value="portfolio">Portfolio</option></select><select id=sbtheme><option value="dark">Dark theme</option><option value="light">Light theme</option></select><input id=sbcontact placeholder="Phone / WhatsApp / email (optional)"><button class=act data-act="smartBuild">Build website + add skills</button><div id=sbout></div></div><div class=card><h2>Visual Website Builder</h2><input id=wname placeholder="Site name" value="My Business">
   <input id=wh placeholder="Hero heading" value="Welcome"><textarea id=wt placeholder="Hero text">We help customers every day.</textarea>
   <textarea id=wf placeholder="Features (one per line)">Fast service\nFair prices\nFriendly team</textarea>
   <button class=act data-act="buildSite">Build website</button><pre id=wout></pre>
   ${sites.sites.map(x=>`<p>🌐 ${esc(x.name)} · <a href="/api/builder/preview?path=${encodeURIComponent(x.path)}" target="_blank" rel="noopener">Open preview</a></p><iframe sandbox title="Preview of ${esc(x.name)}" loading="lazy" src="/api/builder/preview?path=${encodeURIComponent(x.path)}" class="previewFrame"></iframe>`).join("")}</div>
   <div class=card><h2>Templates & Projects</h2><div id=tpl>Loading templates…</div><input id=pname placeholder="Project name"><button class=act data-act="saveProject">Save project</button><div id=plist></div><h2>App Builder</h2><input id=aname placeholder="App name"><textarea id=adesc placeholder="Description"></textarea>
   <select id=akind><option>fastapi</option><option>html</option></select><button class=act data-act="buildApp">Generate app zip</button><pre id=aout></pre></div>`;loadBuilderExtras()}
  if(page=="Studio"){const d=await api("/api/studio/status");const h=await api("/api/studio/history");
   m.innerHTML=`<div class=card><h2>🎨 Image & Video Studio</h2><p class=mut>${esc(d.honest_note)}</p><p>Image tools: ${d.pil?"ready":"unavailable"} · Video tools: ${d.ffmpeg?"ready":"ei feature ekhon server-e chalu nai"}</p>${d.ffmpeg?"":'<p class=bad>Video button ekhon bondho — server-e video feature chalu nai, tai click kore labh nai. Image tools cholbe.</p>'}
   <input id=ip placeholder="Image prompt e.g. calm spa poster"><select id=istyle><option>modern</option><option>minimal</option><option>bold</option><option>natural</option></select>
   <button class=act data-act="makeAiImage">✨ Generate AI image (free, no key)</button>
   <select id=aimodel><option value="auto">auto (best free)</option><option value="turbo">turbo (fast)</option></select>
   <button class=ghost data-act="makeImage">Generate local art (not AI diffusion)</button>
   <p class=mut>AI image is free with no key (OVHcloud SDXL → Pollinations fallback, best-effort): prompt is sent to the provider that answers, can be slow/rate-limited. Local art works offline.</p><div id=iout></div>
   <h3>Video slideshow (ekhon server-e bondho thakte pare)</h3><input id=vt placeholder="Video title"><textarea id=vscenes placeholder="One scene text per line">Plant problem hook\nCare tip\nFollow for more</textarea>
   <button class=act data-act="makeVideo" ${d.ffmpeg?"":"disabled"}>Make slideshow MP4</button><div id=vout></div>
   <h3>🎬 Video maker: prompt + picture (ekhon server-e bondho thakte pare, AI video na)</h3>
    <input id=vmPrompt placeholder="Prompt / caption text"><input type=file id=vmPic accept="image/*">
    <select id=vmAspect><option>9:16</option><option>16:9</option><option>1:1</option></select>
    <input id=vmSecs type="number" value="5" min="2" max="30" title="Seconds">
    <button class=act data-act="videoMaker" ${d.ffmpeg?"":"disabled"}>Make video from prompt + picture</button><div id=vmOut></div>
    <h3>🖼 Image edit (basic, local)</h3><input type=file id=iePic accept="image/*">
    <input id=ieW type="number" placeholder="Width (0=keep)"><input id=ieH type="number" placeholder="Height (0=keep)">
    <input id=ieText placeholder="Text overlay (optional)">
    <label><input type="checkbox" id=ieGray> Grayscale</label><label><input type="checkbox" id=ieFlip> Flip</label>
    <button class=act data-act="imageEdit">Edit image</button><div id=ieOut></div>
    <h3>✂ Video edit (ekhon server-e bondho thakte pare)</h3><input type=file id=veFile accept="video/*">
    <input id=veStart type="number" value="0" title="Trim start sec"><input id=veEnd type="number" value="0" title="Trim end sec (0=to end)">
    <button class=act data-act="videoTrim" ${d.ffmpeg?"":"disabled"}>Trim</button>
    <button class=act data-act="videoResize" ${d.ffmpeg?"":"disabled"}>Resize 9:16</button>
    <button class=act data-act="videoMute" ${d.ffmpeg?"":"disabled"}>Mute audio</button>
    <input type=file id=veSubs accept=".srt,.ass,.vtt"><button class=act data-act="videoSubs" ${d.ffmpeg?"":"disabled"}>Burn subtitles</button>
    <input type=file id=veAudio accept="audio/*"><button class=act data-act="videoAudio" ${d.ffmpeg?"":"disabled"}>Replace audio</button>
    <input type=file id=veMerge accept="video/*" multiple><button class=act data-act="videoMerge" ${d.ffmpeg?"":"disabled"}>Merge videos</button>
    <div id=veOut></div>
    <h3>History</h3>${h.generations.map(g=>`<p>${esc(g.kind)}: ${esc(g.prompt)} <span class=mut>${esc(g.engine)}</span> <a href="/api/files/download?path=${encodeURIComponent(g.path)}">Download</a></p>`).join("")||"No generations yet"}</div>`}
  if(page=="Files"){const d=await api("/api/files");
   m.innerHTML=`<div class=card><h2>📚 Document Q&A</h2><p class=mut>Upload txt/md/csv/json/log/pdf (5 MB) and ask questions — answers grounded in your document with citations.</p><input type=file id=docFile accept=".txt,.md,.csv,.json,.log,.pdf"><button class=act data-act="docUpload">Upload document</button><div id=docList>Loading…</div><input id=docQ placeholder="Question about the selected document (empty = summarise)"><div id=docOut></div></div>
   <div class=card><h2>🔤 OCR — image to text</h2><p class=mut>Free vision OCR (best-effort). Upload PNG/JPG with text.</p><input type=file id=ocrFile accept="image/*"><button class=act data-act="ocrRun">Extract text</button><div id=ocrOut></div></div>
   <div class=card><h2>File Manager (sandboxed)</h2><p class=mut>${esc(d.sandbox)}</p>
   ${d.files.map(f=>`<p>📄 ${esc(f.path)} (${f.size} bytes) <button class=ghost data-act="readFile" data-arg="${esc(f.path)}">Read</button></p>`).join("")||"No files"}
   <h3>Ask / summarise a file</h3><input id=fap placeholder="filename.md"><input id=faq placeholder="Question (empty = summarise)"><button class=act data-act="fileAsk">Ask file</button><pre id=faout></pre><input id=fp placeholder="filename.md"><textarea id=fc placeholder="Content"></textarea>
   <button class=act data-act="writeFile">Write file</button><pre id=out></pre></div>
   <div class=card><h2>Document Creator</h2><input id=dt placeholder="Title"><textarea id=dc placeholder="Content"></textarea>
   <button class=act data-act="createDoc">Create document</button></div>
   <div class=card><h2>PDF Creator + Reader</h2><input id=pt placeholder="PDF title"><textarea id=pc placeholder="PDF content"></textarea><button class=act data-act="makePdf">Create PDF</button><input type=file id=pdf accept=".pdf"><button class=ghost data-act="readPdf">Read PDF</button><pre id=pdfout></pre></div><div class=card><h2>Data Analyst (CSV / JSON / TXT / Excel)</h2><input type=file id=csv accept=".csv,.json,.txt,.xlsx"><button class=act data-act="uploadCsv">Analyse file</button><div id=csvout></div></div>`;loadDocs()}
  if(page=="Memory"){const d=await api("/api/memory");
   m.innerHTML=`<div class=card><h2>Memory Center (Zero-Loss)</h2><input id=mq placeholder="Search memory by meaning keywords"><button class=act data-act="searchMem">Search memory</button><pre id=mout></pre><input id=mk placeholder="Key"><textarea id=mv placeholder="Value"></textarea>
   <input id=mc placeholder="Category" value="general"><button class=act data-act="saveMem">Save memory</button><button class=ghost data-act="clearMem">Clear all memory</button><p class=mut>Memory is user-controlled: review, edit (save same key) or delete below. Secrets are refused.</p>
   ${d.memory.map(x=>`<p><b>${esc(x.key)}</b> [${esc(x.category)}]: ${esc(x.value)} <button class=ghost data-act="delMem" data-arg="${esc(x.key)}">Delete</button></p>`).join("")}</div>`}
  if(page=="Integrations"){const d=await api("/api/integrations");
   m.innerHTML=`<div class=card><h2>Integrations</h2><p class=mut>“Not connected” means that service needs your own account/credentials — nothing is connected or sent automatically.</p>${d.integrations.filter(i=>i.name!=="HTTPS / public hosting").map(i=>`<p><b>${esc(i.name==="Cloud AI (Groq/Gemini/OpenRouter/Ember)"?"Cloud AI (free, no key)":i.name)}</b> <span class="badge">${esc(i.status)}</span> <span class=mut>${esc(i.cost)}</span><br><span class=mut>${esc(i.detail||"")}</span></p>`).join("")}</div>
   <div class=card><h2>Email (SMTP, env credentials)</h2><div id=em>Loading…</div><input id=eto placeholder="To"><input id=esub placeholder="Subject"><textarea id=ebody placeholder="Body"></textarea><button class=act data-act="emailTest">Test connection</button><button class=ghost id=emailSendBtn data-act="emailSend" disabled title="Email is not configured yet">Send (confirm)</button><pre id=eout></pre></div>
   <div class=card><h2>Social draft queue (no fake posting)</h2><input id=splat placeholder="Platform"><textarea id=scon placeholder="Post content"></textarea><button class=act data-act="socialDraft">Save draft</button><pre id=sout2></pre></div>
   <div class=card><h2>MCP plugins</h2><input id=mname placeholder="Server name"><input id=mcmd placeholder="Command (e.g. npx)"><input id=margs placeholder="Args"><button class=act data-act="mcpAdd">Register MCP server</button><div id=mcplist></div></div>`;loadIntegrations2()}
  if(page=="Tools"){await renderTools(m)}
  if(page=="Help"){await renderHelp(m)}
  if(page=="Settings"){const d=await api("/api/settings");const logs=await api("/api/logs");
   m.innerHTML=`<div class=card><h2>Settings</h2><p class=mut>Your saved settings. Secrets are never stored here.</p>
   <input id=sk placeholder="Setting key (secrets rejected)"><input id=sv placeholder="Value"><button class=act data-act="saveSetting">Save</button>
   ${Object.keys(d.settings||{}).length?Object.entries(d.settings).map(([k,v])=>`<p><b>${esc(k)}</b>: ${esc(v==="true"?"On":v==="false"?"Off":v)}</p>`).join(""):'<p class=mut>No settings saved yet.</p>'}</div>
   <div class=card><h2>📊 Admin analytics</h2><p class=mut>Real DB counts (admin only).</p><div id=analyticsOut>Loading analytics…</div><button class=ghost data-act="loadAnalytics">↻ Refresh analytics</button></div>
   <div class=card><h2>🔑 My API keys</h2><p class=mut>Use AI LIFE RESCUE from your own app: POST /api/v1/chat with Authorization: Bearer &lt;key&gt;. Free, rate-limited. Key shown once only.</p><input id=keyName placeholder="Key name"><button class=act data-act="keyCreate">Create API key</button><div id=keyOut></div><div id=keyList>Loading…</div></div>
   <div class=card><h2>⏰ Reminders & notifications</h2><p class=mut>Browser notification (opt-in) while a tab is open — no server push.</p><button class=ghost data-act="notifEnable">Enable notifications</button><span id=notifState class=mut></span><input id=remTitle placeholder="Reminder title"><input id=remAt type="datetime-local"><select id=remRepeat><option value="none">Once</option><option value="daily">Daily</option><option value="weekly">Weekly</option></select><button class=act data-act="remCreate">Add reminder</button><div id=remList>Loading…</div></div>
   <div class=card><h2>📧 My email</h2><p class=mut id=myEmail>Loading…</p><input id=myEmailIn type=email placeholder="you@example.com"><button class=act data-act="saveMyEmail">Save email</button><p class=mut>Stored in the app database. Only the admin can see user emails; never sold.</p></div>
   <div class=card><h2>💬 Feedback</h2><textarea id=fbMsg placeholder="What should we improve first?"></textarea><button class=act data-act="sendFeedback">Send feedback</button><div id=fbOut></div></div>
   <div class=card><h2>👥 Admin: invitations & users</h2><button class=act data-act="makeInvite">Create invitation token</button><button class=ghost data-act="listUsers">List users</button><button class=ghost data-act="exportUsersCsv">⬇ Export users CSV</button><div id=invout></div></div>
   <div class=card><h2>🔐 Security matrix & backup</h2><div id=sec>Loading…</div><button class=act data-act="makeBackup">Backup database</button><pre id=bkout></pre></div><div class=card><h2>Activity logs</h2>${logs.logs.map(l=>`<p class=mut>${esc(fmtTime(l.created))} · ${esc(l.event)} ${esc(l.detail)}</p>`).join("")||"<p class=mut>No activity yet.</p>"}</div>`;loadSecurity();loadMyEmail();loadKeys();loadReminders();loadAnalytics();notifState()}
 }catch(e){m.innerHTML=`<div class=card><span class=bad>Error: ${esc(e.message)}</span><p class=mut>Rescue: is backend running? python -m uvicorn backend.main:app --port 8000</p></div>`}
 translateDOM();
}

// ===== v11 chat platform =====
let _convId=null,_convs=[],_attachIds=[];
async function renderChat(m){
 const md=await api("/api/v11/models").catch(()=>({ollama:{models:[]},provider:{}}));
 const models=((md.ollama&&md.ollama.models)||[]).slice().sort((a,b)=>(b.name==="llama3.2:3b")-(a.name==="llama3.2:3b"));
 const cloud=(md.cloud_models||[]).filter(x=>x.available&&!x.retired);const cloudOpts=cloud.map(x=>`<option value="${esc(x.id)}">Free AI (auto best)</option>`).join("");
 const cd=await api("/api/v11/conversations").catch(()=>({conversations:[]}));
 _convs=cd.conversations;
 let msgs=[];let _taskNew=false;
 try{if(sessionStorage.getItem("alr_task")&&!window._alrTaskStarting){window._alrTaskStarting=true;const _nc=await api("/api/v11/conversations","POST",{title:"New conversation"});if(_nc&&_nc.id){_convId=_nc.id;_convs=[_nc,..._convs.filter(c=>c.id!==_nc.id)];_taskNew=true}}}catch(e){window._alrTaskStarting=false}
 if(!_taskNew){if(!_convId||!_convs.find(c=>c.id===_convId))_convId=_convs.length?_convs[0].id:null;
 if(_convId){const d=await api("/api/v11/conversations/"+_convId).catch(()=>({messages:[]}));msgs=d.messages}}
 const sug=["Who are you?","Research the latest AI news with sources","Write a business plan for a cleaning service","Explain photosynthesis in Bangla"];
 m.innerHTML=`<div class=card><h2>🌐 Web search chat + ⚖️ Compare models</h2><p class=mut>Free web search with sources cited, or same question to 2 free models side by side.</p><input id=v127q placeholder="Ask with web search / compare models"><button class=act data-act="webChat">🌐 Search + answer</button><button class=ghost data-act="compareModels">⚖️ Compare 2 models</button><div id=v127out></div></div><div class="chatLayout">
  <aside class="convSide card">
   <button class=act data-act="newConv">+ New conversation</button>
   <input id=convSearch placeholder="Search conversations…" aria-label="Search conversations">
   <div id=convList>${convListHTML(_convs)}</div>
  </aside>
  <section class="card chatCard">
   <div class=chatBar><h2>AI LIFE RESCUE Chat</h2>
   <label>AI <select id=modelSel class=autoW>${cloudOpts}${models.map(x=>`<option value="${esc(x.name)}">Local AI (fast)</option>`).join("")}${(!cloud.some(x=>x.available)&&!models.length)?'<option value="">No model available (fallback)</option>':""}</select></label>
   <span class=mut>${md.real_ai_available?"🟢 Real AI":"🔴 Fallback — free models busy, retry soon"}</span>
   <span id=streamState class=mut role=status aria-live=polite></span></div>
   <div id=hist class=chatHist>${msgs.length?msgs.map(msgHTML).join(""):`<div class=welcome><h3>👋 Welcome to AI LIFE RESCUE</h3><p class=mut>Ask anything in English, Bangla, Banglish, Hindi (हिन्दी) or Urdu (اردو). Attach TXT/PDF/DOCX/CSV/XLSX/image files (max 5MB).</p><div class=quick>${sug.map(x=>`<button data-act="suggest" data-arg="${esc(x)}">${esc(x)}</button>`).join("")}</div></div>`}</div>
   <div id=attachChips></div><pre id=out></pre>
   <textarea id=msg rows=3 placeholder="Ask anything / give a task… (Enter to send, Shift+Enter new line)"></textarea>
   <div class=chatActions><button class=act data-act="sendChat">Send</button><button class=ghost data-act="stopChat">■ Stop</button>
   <label class="ghost fileBtn">📎 Attach file<input type=file id=attach accept=".txt,.md,.csv,.json,.pdf,.docx,.xlsx,.png,.jpg,.jpeg,.gif,.webp" class=hiddenFile></label>
   <button class=ghost data-act="regenChat">↻ Regenerate</button>
   <button class=ghost data-act="shareConv">🔗 Share</button>
   <button class=ghost data-act="planOnly">Plan only</button>
   <button class=ghost data-act="clearConv">Clear</button>
    </div>
    <div class=voicePanel id=voicePanel>
     <button class=voiceOrb id=voiceOrb data-act="voiceChat" aria-label="Start or stop hands-free voice chat" aria-pressed="false">🎙</button>
     <div class=voiceMain>
      <div class=voiceHead><b>🎙 Voice chat (free)</b><span id=voiceStatus class=voiceStatus role=status aria-live=polite>OFF — tap the mic, then just speak</span></div>
      <div id=voiceLive class=voiceLive aria-live=polite></div>
      <div class=voiceControls>
       <label>Speak <select id=voiceLangSel aria-label="Voice recognition language"><option value="auto">Auto (app language)</option><option value="en-US">English</option><option value="bn-BD">বাংলা Bangla</option><option value="hi-IN">हिन्दी Hindi</option><option value="ur-PK">اردو Urdu</option></select></label>
       <label>Reply voice <select id=voiceReplySel aria-label="Read replies aloud"><option value="1">On</option><option value="0">Off</option></select></label>
       <label>Speed <select id=voiceRateSel aria-label="Voice speed"><option value="0.9">Slow</option><option value="1">Normal</option><option value="1.15">Fast</option></select></label>
       <button class=ghost data-act="voiceIn">🎤 Dictate once</button>
       <button class=ghost data-act="voiceOut">🔊 Read reply</button>
       <button class=ghost data-act="voiceStop">■ Stop voice</button>
      </div>
      <p class=mut>Hands-free: tap mic → speak Bangla / English / Hindi / Urdu → it auto-sends after a short pause and reads the reply aloud, then listens again. Tap mic while it speaks to interrupt. Free browser voice (Chrome/Edge best); mic runs only after your tap. Shortcut: Ctrl+Shift+V.</p>
     </div>
    </div>
   <div id=shareOut></div>
  </section></div>`;
 const at=$("attach");if(at)at.addEventListener("change",uploadAttach);
 const cs=$("convSearch");if(cs)cs.addEventListener("input",async()=>{const d=await api("/api/v11/conversations?q="+encodeURIComponent(cs.value));_convs=d.conversations;$("convList").innerHTML=convListHTML(_convs)});
 const ta=$("msg");if(ta){try{const _draft=localStorage.getItem("alr_chat_draft");if(_draft&&!ta.value&&!sessionStorage.getItem("alr_task"))ta.value=_draft}catch(e){}ta.addEventListener("input",()=>{try{localStorage.setItem("alr_chat_draft",ta.value)}catch(e){}});ta.addEventListener("keydown",e=>{if(e.key==="Enter"&&!e.shiftKey){e.preventDefault();sendChat()}})}try{const _tk=sessionStorage.getItem("alr_task");if(_tk&&TASK_PROMPTS[_tk]&&ta){if(!ta.value)ta.value=TASK_PROMPTS[_tk];sessionStorage.removeItem("alr_task");window._alrTaskStarting=false;ta.focus();ta.setSelectionRange(ta.value.length,ta.value.length)}}catch(e){}/* intent deep-link: prefill only, never auto-send */
 voiceInitPanel();
 const hist=$("hist");if(hist)hist.scrollTop=hist.scrollHeight;
}
function convListHTML(list){return list.length?list.map(c=>`<div class="convItem ${c.id===_convId?"on":""}">
 <button class=convTitle data-act="openConv" data-arg="${esc(c.id)}">${esc(c.title)}<span class=mut> · ${c.message_count} msg${c.shared?" · 🔗 shared":""}<br>${esc(fmtTime(c.updated))}</span></button>
 <button class=ghost title="Rename" data-act="renameConv" data-arg="${esc(c.id)}">✏️</button>
 <button class=ghost title="Delete" data-act="delConv" data-arg="${esc(c.id)}">🗑</button></div>`).join(""):'<p class=mut>No conversations yet.</p>'}
function msgHTML(x){return `<div class="bubble ${x.role==="user"?"user":"assistant"}" data-mid="${esc(x.id)}">
 <div class=who>${esc(x.role)}${x.created?" · "+esc(fmtTime(x.created)):""}${x.edited?" · edited":""}</div>
 <div class=msgBody>${mdSafe(x.content)}</div>
 <div class=msgActions><button class=ghost data-act="copyMsg" data-arg="${esc(x.id)}">Copy</button>
 ${x.role==="user"?`<button class=ghost data-act="editMsg" data-arg="${esc(x.id)}">Edit</button>`:""}</div></div>`}
async function newConv(){const d=await api("/api/v11/conversations","POST",{title:"New conversation"});_convId=d.id;_attachIds=[];render()}
async function openConv(id){_convId=id;_attachIds=[];render()}
async function renameConv(id){const c=_convs.find(x=>x.id===id);const t=prompt("Rename conversation",c?c.title:"");if(!t)return;await api("/api/v11/conversations/"+id,"PATCH",{title:t});render()}
async function delConv(id){if(!confirm("Delete this conversation permanently?"))return;await api(`/api/v11/conversations/${id}?confirm=true`,"DELETE");if(_convId===id)_convId=null;render()}
async function clearConv(){if(!_convId||!confirm("Clear all messages in this conversation?"))return;await api(`/api/v11/conversations/${_convId}/clear?confirm=true`,"POST",{});render()}
function suggest(x){$("msg").value=x;sendChat()}
async function uploadAttach(){const f=$("attach").files[0];if(!f)return;
 if(f.size>5*1024*1024){toast("File too large (max 5MB)","bad");return}
 if(!_convId)await newConvSilent();
 const fd=new FormData();fd.append("file",f);
 $("attachChips").innerHTML="<span class=spin></span> Uploading "+esc(f.name)+"…";
 try{const r=await fetch(`/api/v11/conversations/${_convId}/upload`,{method:"POST",headers:{"X-CSRF-Token":csrf()},body:fd});
  const d=await r.json();if(!r.ok)throw new Error(d.detail||r.status);
  _attachIds.push(d.id);
  $("attachChips").innerHTML+=`<span class=chip>📎 ${esc(d.filename)} (${d.size} bytes) — ${esc(d.note)} <button class=ghost data-act="removeAttach" data-arg="${esc(d.id)}">✕</button></span>`;
 }catch(e){$("attachChips").textContent="Upload failed: "+e.message}}
async function newConvSilent(){const d=await api("/api/v11/conversations","POST",{title:"New conversation"});_convId=d.id}
async function removeAttach(id){_attachIds=_attachIds.filter(x=>x!==id);await api("/api/v11/uploads/"+id,"DELETE").catch(()=>{});render()}
async function shareConv(){if(!_convId){toast("Start a conversation first","bad");return}
 if(!confirm("Create a read-only share link? Anyone with the link can read this conversation for 30 days (or until revoked). On localhost it only works on this machine."))return;
 const d=await api(`/api/v11/conversations/${_convId}/share`,"POST",{});
 const url=location.origin+d.path;
 $("shareOut").innerHTML=`<p>🔗 <a href="${esc(url)}" target="_blank" rel="noopener">${esc(url)}</a>
 <button class=ghost data-act="copyShare" data-arg="${esc(url)}">Copy link</button>
 <button class=ghost data-act="revokeShare">Revoke all links</button></p><p class=mut>${esc(d.warning)}</p>`}
function copyShare(u){navigator.clipboard&&navigator.clipboard.writeText(u);toast("Share link copied")}
async function revokeShare(){await api(`/api/v11/conversations/${_convId}/share`,"DELETE");$("shareOut").innerHTML="<p class=mut>Share links revoked.</p>";toast("Revoked")}
async function editMsg(id){const el=document.querySelector(`[data-mid="${id}"] .msgBody`);const cur=el?el.innerText:"";
 const t=prompt("Edit your message (reply will regenerate)",cur);if(!t)return;
 $("out").textContent="Regenerating…";
 try{const d=await api(`/api/v11/conversations/${_convId}/messages/${id}/edit`,"POST",{content:t,language:LANG,model:($("modelSel")?$("modelSel").value||null:null)});toast("Edited · "+d.mode);render()}
 catch(e){$("out").textContent="Error: "+e.message}}
async function regenChat(){if(!_convId)return;$("out").textContent="Regenerating…";
 try{const d=await api(`/api/v11/conversations/${_convId}/regenerate`,"POST",{content:"",language:LANG,model:($("modelSel")?$("modelSel").value||null:null)});toast("Regenerated · "+d.mode);render()}
 catch(e){$("out").textContent="Error: "+e.message}}
let _chatBusy=false;let _chatAbort=null;function stopChat(){voiceStopSpeaking();if(_chatAbort){_chatAbort.abort();toast("Stopped — note: local model may finish in background.")}}
async function sendChat(){if(_chatBusy)return;const msgEl=$("msg");const msg=msgEl.value.trim();if(!msg)return;
 /* PII guard: warn before NID/OTP/passport values leave the browser.
    Backend guard also blocks provider send; this stops it earlier. */
 const _pii=/\b(otp|pin|password)\b[^0-9]{0,20}\d{4,8}\b/i.test(msg)||/(nid|national id)[^0-9]{0,25}\d{10,17}/i.test(msg)||/\b\d{13}\b|\b\d{17}\b/.test(msg.replace(/[০-৯]/g,d=>"০১২৩৪৫৬৭৮৯".indexOf(d)));
 if(_pii&&!confirm("⚠️ Message-e OTP/PIN/NID number ache mone hocche. Egulo chat-e paste korben na — bank/bKash kokhono chay na.\n\nCancel chap diye number muche din (recommended). OK dile pathano hobe, kintu server AI provider-er kache pathabe na, warning dibe."))return;
 _chatBusy=true;const _sendBtn=document.querySelector('[data-act="sendChat"]');if(_sendBtn){_sendBtn.disabled=true;_sendBtn.textContent="পাঠানো হচ্ছে…"}const ss=$("streamState");if(ss)ss.innerHTML="<span class=spin></span> Thinking…";
 if(!_convId)await newConvSilent();
 $("hist").innerHTML+=`<div class="bubble user"><div class=who>user</div><div class=msgBody>${mdSafe(msg)}</div></div>`;
 msgEl.value="";const t0=Date.now();
 const tick=setInterval(()=>{if(ss)ss.innerHTML="<span class=spin></span> Thinking… "+Math.round((Date.now()-t0)/1000)+"s"},1000);
 try{const r=await fetch(`/api/v11/conversations/${_convId}/messages`,{method:"POST",
   headers:{"Content-Type":"application/json","X-CSRF-Token":csrf()},
   body:JSON.stringify({message:msg,language:LANG,model:($("modelSel")?$("modelSel").value||null:null),attachment_ids:_attachIds}),
   signal:(_chatAbort=new AbortController()).signal});
  const d=await r.json();if(!r.ok)throw new Error(d.detail||r.status);
  _attachIds=[];try{localStorage.removeItem("alr_chat_draft")}catch(e){}
  if(d.crisis){$("out").innerHTML=`<span class=bad>🆘 ${esc(d.reply)}</span>`}
  $("hist").innerHTML+=`<div class="bubble assistant" data-mid="${esc(d.assistant_message_id)}"><div class=who>assistant</div><div class=msgBody>${mdSafe(d.reply)}</div><div class=msgActions><button class=ghost data-act="copyMsg" data-arg="${esc(d.assistant_message_id)}">Copy</button></div></div>`;
  toast("Reply ready");voiceOnReply(d.reply);
  const cd=await api("/api/v11/conversations").catch(()=>null);
  if(cd){_convs=cd.conversations;const cl=$("convList");if(cl)cl.innerHTML=convListHTML(_convs)}
 }catch(e){if(e.name==="AbortError"){toast("Stopped");if(msgEl&&!msgEl.value)msgEl.value=msg}else{$("out").textContent="Net/AI problem hoise — apnar lekha ta rekhe dilam, abar Send chap din। ("+e.message+")";if(msgEl&&!msgEl.value)msgEl.value=msg;try{localStorage.setItem("alr_chat_draft",msg)}catch(_e){}}voiceOnChatError()}
 clearInterval(tick);_chatBusy=false;if(_sendBtn){_sendBtn.disabled=false;_sendBtn.textContent="Send"}if(ss)ss.textContent="";
 const hist=$("hist");if(hist)hist.scrollTop=hist.scrollHeight}
async function planOnly(){const d=await api("/api/plan","POST",{title:$("msg").value});$("out").textContent=d.steps.map((s,i)=>`${i+1}. [${s.agent}] ${s.title}`).join("\n")}
async function fetchUrl(){const stop=busy($("out"),"Fetching page…","Reading the page text and links.");try{const d=await api("/api/research/fetch?url="+encodeURIComponent($("url").value));stop();$("out").innerHTML=`${d.title?`<h3>${esc(d.title)}</h3>`:""}<p>${esc(d.text||"No readable text found on this page.")}</p>`+linksHTML(d.links)}catch(e){stop();$("out").textContent="Error: "+e.message}}
async function saveRes(){await api("/api/research","POST",{title:$("rt").value,notes:$("rn").value});render()}
async function createTask(){const stop=busy($("out"),"Creating + planning task…","Splitting it into steps.");try{const d=await api("/api/tasks","POST",{title:$("tt").value,description:$("td").value});stop();toast("✅ Task created · agent: "+d.agent);render()}catch(e){stop();if($("out"))$("out").textContent="Error: "+e.message;toast("⚠️ "+e.message,"bad")}}
async function runTask(id){const stop=busy($("taskOut-"+id),"Running task…","Free AI working — often 10–60 seconds. Keep this tab open.");try{const d=await api(`/api/tasks/${id}/run`,"POST",{});stop();toast("✅ Task "+d.status+" ("+d.mode+")");render()}catch(e){stop();const el=$("taskOut-"+id);if(el)el.innerHTML=`<p class=bad>⚠️ ${esc(e.message)}</p>`;toast("⚠️ "+e.message,"bad")}}
async function delTask(id){if(confirm(t("Delete task?"))){await api(`/api/tasks/${id}?confirm=true`,"DELETE");render()}}
async function createSkill(){if(!$("sn").value.trim()||!$("ss").value.trim()){toast("Skill name + steps required","bad");return}try{await api("/api/skills","POST",{name:$("sn").value,description:$("sd").value,permissions:$("sp").value,steps:$("ss").value});render()}catch(e){alert(e.message)}}
async function runSkill(id){const inp=$("skillIn-"+id),out=$("skillOut-"+id);const v=inp?inp.value.trim():"";const stop=busy(out,"Running skill…","Free AI reply — often 10–60 seconds.");try{const d=await api(`/api/v128/skills/${id}/run`,"POST",{input:v});stop();if(out)out.innerHTML=`<div class=card><b>Result</b> <span class=mut>${esc(d.mode)}</span><div class=mdOut>${mdSafe(d.output)}</div></div>`;toast("Skill done ✅")}catch(e){stop();if(out)out.innerHTML=`<p class=mut>⚠️ ${esc(e.message)}</p>`;toast(e.message,"bad")}}
async function testSkill(id){const out=$("skillOut-"+id);const stop=busy(out,"Testing skill…","Checking the steps are safe.");try{const d=await api(`/api/skills/${id}/test`,"POST",{});stop();const msg=d.passed?"✅ Test passed — skill active. Now write your input above and Run skill.":"❌ Test failed — check the steps (dangerous commands are rejected).";if(out)out.innerHTML=`<p>${msg}</p>`;toast(msg,d.passed?"":"bad")}catch(e){stop();if(out)out.innerHTML=`<p class=mut>⚠️ ${esc(e.message)}</p>`}}
async function delSkill(id){if(confirm(t("Delete skill?"))){await api(`/api/skills/${id}?confirm=true`,"DELETE");render()}}
async function createSched(){await api("/api/schedules","POST",{title:$("st").value,action:$("sa").value,run_at:new Date($("sr").value).toISOString()});render()}
async function runDue(){const d=await api("/api/schedules/run-due","POST",{});alert(t("Ran "+d.ran+" due schedule(s)"));render()}
async function readFile(p){const d=await api("/api/files/read?path="+encodeURIComponent(p));$("out").textContent=d.content}
async function writeFile(){await api("/api/files/write","POST",{path:$("fp").value,content:$("fc").value});render()}
async function createDoc(){const d=await api("/api/documents","POST",{title:$("dt").value,content:$("dc").value});alert(t("Created "+d.path));render()}
async function uploadCsv(){const f=$("csv").files[0];if(!f){toast("Choose a data file first","bad");return}const fd=new FormData();fd.append("file",f);$("csvout").textContent="Analysing…";try{const r=await fetch("/api/v10/data/analyse-file",{method:"POST",headers:{"X-CSRF-Token":csrf()},body:fd});const d=await r.json();if(!r.ok)throw new Error(d.detail||r.status);const maxY=d.chart?Math.max(...d.chart.series.map(x=>Math.abs(x.y)),1):1;$("csvout").innerHTML=`<p><b>${esc(d.filename)}</b> (${esc(d.format)}) · ${d.rows} rows · ${d.columns.length} columns · missing ${d.cleaning.missing_cells} · duplicates ${d.cleaning.duplicate_rows}</p>`+(d.chart?`<h3>${esc(d.chart.y)} by ${esc(d.chart.x)}</h3>`+d.chart.series.map(x=>`<p class=mut>${esc(String(x.x))}: <b>${x.y}</b> <span style="display:inline-block;height:10px;background:var(--acc,#8b5cf6);width:${Math.round(Math.abs(x.y)/maxY*160)}px"></span></p>`).join(""):"")+`<pre>${esc(JSON.stringify(d.summary,null,2))}</pre><h3>Preview</h3><pre>${esc(JSON.stringify(d.preview,null,2))}</pre>`}catch(e){$("csvout").textContent="Error: "+e.message}}
async function saveMem(){const _k=$("mk").value,_v=$("mv").value;if(/password|otp|pin\s*code|api[_ -]?key|secret|bkash\s*pin|nagad\s*pin/i.test(_k+" "+_v)||/\b\d{13}\b|\b\d{17}\b/.test(_v)){toast("⚠️ OTP/PIN/password/NID memory-te rakha hoy na — save bondho.","bad");return}await api("/api/memory","POST",{key:_k,value:_v,category:$("mc").value});render()}
async function delMem(k){if(confirm(t("Delete memory?"))){await api("/api/memory/"+encodeURIComponent(k)+"?confirm=true","DELETE");render()}}
async function loadSecurity(){try{const d=await api("/api/security/matrix");$("sec").innerHTML=d.permissions.map(p=>`<p>${esc(p.key)} [${esc(p.risk)}]: <b>${p.enabled?"ON":"OFF"}</b> <span class=mut>${esc(p.description)}</span></p>`).join("")+`<p class=mut>${esc(d.credentials)}</p>`}catch(e){}}
async function makeInvite(){try{const d=await api("/api/admin/invitations","POST",{role:"user"});$("invout").textContent="Invite token (shown once): "+d.invite_token}catch(e){$("invout").textContent=e.message}}
async function listUsers(){try{const d=await api("/api/admin/users");$("invout").innerHTML="<p class=mut>"+esc(d.note||"")+"</p><table><tr><th>Username</th><th>Email</th><th>Role</th><th>Signup</th><th>Plan</th></tr>"+d.users.map(u=>`<tr><td>${esc(u.username)}</td><td>${esc(u.email||"—")}</td><td>${esc(u.role)}</td><td>${esc((u.signup_date||"").slice(0,10))}</td><td>${esc(u.plan||"—")}</td></tr>`).join("")+"</table>"}catch(e){$("invout").textContent=e.message}}
async function exportUsersCsv(){try{const r=await fetch("/api/admin/users.csv");if(!r.ok)throw new Error("Admin only");const b=await r.blob();const a=document.createElement("a");a.href=URL.createObjectURL(b);a.download="ai-life-rescue-users.csv";a.click()}catch(e){alert(e.message)}}
async function loadMyEmail(){try{const st=await (await fetch("/api/auth/status")).json();const el=$("myEmail");if(el)el.textContent=st.user&&st.user.email?("Your email: "+st.user.email):"No email saved yet — add one so we can reach you about your account (optional)."}catch(e){}}
async function sendFeedback(){try{const d=await api("/api/v125/feedback","POST",{message:$("fbMsg").value});$("fbOut").textContent=d.note;$("fbMsg").value=""}catch(e){alert(e.message)}}
async function saveMyEmail(){try{await api("/api/auth/email","POST",{email:$("myEmailIn").value});toast("Email saved");loadMyEmail()}catch(e){alert(e.message)}}
async function makeBackup(){const d=await api("/api/backup","POST",{});$("bkout").innerHTML=`Backup saved: ${esc(d.path)} (${d.size} bytes) <span class=mut>${esc(d.note||"Stored outside workspace; admin restore only.")}</span>`}
async function saveSetting(){try{await api("/api/settings","POST",{key:$("sk").value,value:$("sv").value});render()}catch(e){alert(e.message)}}
async function deepRes(){const el=$("dout");const stop=busy(el,"Deep research running…","Web-e khujchi, source porchi — sadharonoto 30–90 second lage.");try{const d=await api("/api/research/deep","POST",{query:$("dq").value,max_sources:5});stop();
if(!d.live){const dg=d.retrieval_diagnostic?`<p class=mut>Retrieval: existing fetched ${d.retrieval_diagnostic.existing_fetched??0}, accepted ${d.retrieval_diagnostic.final_fetched??0} · TinyFish env ${d.retrieval_diagnostic.tinyfish_env_present?"ha":"na"}, attempted ${d.retrieval_diagnostic.tinyfish_attempted?"ha":"na"}, TinyFish accepted ${d.retrieval_diagnostic.tinyfish_accepted??0} · env names: ${esc((d.retrieval_diagnostic.tinyfish_env_names_present||[]).join(", ")||"none")} · TF search ${d.retrieval_diagnostic.tinyfish_search_results??0} results, fetch ${d.retrieval_diagnostic.tinyfish_fetch_urls??0}→${d.retrieval_diagnostic.tinyfish_fetch_returned??0} · candidate domains: ${esc((d.retrieval_diagnostic.tinyfish_candidate_domains||[]).join(", ")||"none")} · accepted domains: ${esc((d.retrieval_diagnostic.accepted_domains||[]).join(", ")||"none")} · reject: ${esc(Object.entries(d.retrieval_diagnostic.reject_reasons||{}).filter(([,v])=>v).map(([k,v])=>k+" "+v).join(", ")||"none")}</p>`:"";el.innerHTML=`<p class=bad><b>Live research unavailable.</b> ${esc(d.error||"")}</p><p>${esc(d.summary||"")}</p><p class=mut>${esc(d.rescue||"")}</p>${dg}`;return}
const diag=d.retrieval_diagnostic?`<p class=mut>Retrieval: existing fetched ${d.retrieval_diagnostic.existing_fetched??0}, accepted ${d.retrieval_diagnostic.final_fetched??0} · TinyFish env ${d.retrieval_diagnostic.tinyfish_env_present?"ha":"na"}, attempted ${d.retrieval_diagnostic.tinyfish_attempted?"ha":"na"}, TinyFish accepted ${d.retrieval_diagnostic.tinyfish_accepted??0} · env names: ${esc((d.retrieval_diagnostic.tinyfish_env_names_present||[]).join(", ")||"none")} · TF search ${d.retrieval_diagnostic.tinyfish_search_results??0} results, fetch ${d.retrieval_diagnostic.tinyfish_fetch_urls??0}→${d.retrieval_diagnostic.tinyfish_fetch_returned??0} · candidate domains: ${esc((d.retrieval_diagnostic.tinyfish_candidate_domains||[]).join(", ")||"none")} · accepted domains: ${esc((d.retrieval_diagnostic.accepted_domains||[]).join(", ")||"none")} · reject: ${esc(Object.entries(d.retrieval_diagnostic.reject_reasons||{}).filter(([,v])=>v).map(([k,v])=>k+" "+v).join(", ")||"none")}</p>`:"";const src=(d.citations||[]).filter(c=>c.fetch_ok).map(c=>`<div class="card srcCard"><b>[${c.n}] <a href="${esc(c.url)}" target="_blank" rel="noopener noreferrer">${esc(c.title)}</a></b><br><span class=mut>${c.published_date?"published "+esc(c.published_date)+(c.date_source?" ("+esc(c.date_source)+")":""):"tarikh dewa nai"} · ${c.fetch_ok?"pora geche ✓":"pora jay nai"}${c.source_label?" · "+esc(c.source_label):""}</span><p>${esc((c.excerpt||"").slice(0,500))}</p></div>`).join("");
el.innerHTML=`<p class=mut>Source pawa geche: ${d.fetched_pages_count??(d.citations||[]).filter(c=>c.fetch_ok).length}-ta page pora geche${d.retrieved_at?" · "+esc(d.retrieved_at):""}</p>${d.insufficient_evidence?'<p class=bad><b>Jotheshto bhalo source pawa jay nai — nishchit uttor dewa jacche na, ja pawa geche niche ache.</b></p>':""}${(d.rejected_count??(d.rejected_sources||[]).length)?`<p class=mut>Bad deya source: ${d.rejected_count??d.rejected_sources.length}-ta (irrelevant / pora jay nai) — egulo source hishebe use hoy nai.</p>`:""}${diag}<h3>Source theke pawa tothyo</h3>${(d.verified_facts||[]).map(v=>`<p>[${v.n}] ${esc(v.fact_excerpt.slice(0,400))} <a href="${esc(v.url)}" target="_blank" rel="noopener noreferrer">source</a></p>`).join("")||"<p>Kono page pora jay nai.</p>"}${(d.contradictions||[]).length?`<h3>Source gulor moddhe alada tothyo thakte pare</h3>${d.contradictions.map(c=>`<p class=mut>Source ${esc(c.sources.join(" vs "))}: ${esc(c.values.join(" vs "))} (${esc(c.shared_context.join(", "))}) — duto source-i pore nin.</p>`).join("")}`:""}<p class=mut>Kotota nishchit: ${esc(d.confidence||"jana nai")} — source miliye dekha hoyeche, tobu nijeo source pore nin.</p><h3>AI analysis</h3><div class=mdOut>${mdSafe(d.analysis||"AI analysis banano jay nai; uporer source-er tothyoi ashol proman.")}</div><h3>Sources</h3>${src}`}catch(e){stop();el.textContent=e.message}}
async function v8Plan(){const d=await api("/api/v8/plan","POST",{goal:$("v8goal").value});$("v8out").innerHTML=`<p>Complexity: <b>${esc(d.complexity.level)}</b> (${d.complexity.score}/100)${d.requires_confirmation?' · ⚠ sensitive — confirmation required':''}</p>`+timelineHTML(d.subtasks.map(x=>({label:`[${x.agent}] ${x.title}`,state:"waiting",detail:x.depends_on.length?"depends on "+x.depends_on.join(", "):"no dependencies"})))}
async function v8Run(){$("v8out").innerHTML="<span class=spin></span> Agents working…";let d=await api("/api/v8/runs","POST",{goal:$("v8goal").value});if(d.status==="awaiting_confirmation"){if(!confirm("Sensitive operation detected. Agents will only draft/plan, never send/publish/pay/delete. Continue?")){$("v8out").textContent="Held for confirmation — nothing executed.";return}d=await api(`/api/v8/runs/${d.id}/execute?confirm=true`,"POST",{})}const full=await api(`/api/v8/runs/${d.id}`);$("v8out").innerHTML=`<p>Status: <b>${esc(d.status)}</b> · verification passed: <b>${d.verification?d.verification.passed:"?"}</b> · agent calls: ${d.agent_calls}</p><h3>Execution timeline</h3>`+timelineHTML(full.events.map(e=>({label:e.label,at:e.created,state:e.state,detail:(e.agent?e.agent+" · ":"")+e.detail})))+`<h3>Agent collaboration</h3>`+(full.messages.length?full.messages.map(x=>`<p><b>${esc(x.from_agent)} → ${esc(x.to_agent)}</b> <span class=mut>${esc(x.kind)}</span><br>${esc(x.content)}</p>`).join(""):'<div class=empty>No agent messages</div>')+`<h3>Result</h3><pre>${esc(d.combined||"")}</pre>`+(d.verification&&d.verification.limitations.length?`<p class=mut>Limitations: ${esc(d.verification.limitations.join(" "))}</p>`:"")}
async function swarm(){$("sout").textContent="Agents running in parallel…";const d=await api("/api/agents/parallel","POST",{goal:$("goal").value});$("sout").textContent=d.combined}
async function loadPerms(){try{const d=await api("/api/permissions");$("perms").innerHTML=d.permissions.map(p=>`<p>${p.key}: <b>${p.enabled?'ON':'OFF'}</b> <button class=ghost data-act="setPerm" data-arg="${esc(p.key)}" data-arg2="${p.enabled?0:1}">${p.enabled?'Turn off':'Turn on'}</button></p>`).join("")}catch(e){}}
async function setPerm(k,v){if(v&&!confirm(t("Enable high-risk permission "+k+"?")))return;await api("/api/permissions","POST",{key:k,enabled:!!v,confirm:true});loadPerms()}
async function compRun(dry){if(!dry&&!confirm(t("Execute allowlisted command?")))return;try{const d=await api("/api/computer/run","POST",{command_id:$("cc").value,args:$("ca").value,dry_run:dry,confirm:!dry});$("cout").innerHTML=readableHTML(d)}catch(e){$("cout").textContent=e.message}}
async function schedBg(a){try{const d=a=="status"?await api("/api/scheduler/background/status"):await api("/api/scheduler/background/"+a,"POST",{});$("bout").innerHTML=readableHTML(d)}catch(e){$("bout").textContent="Error: "+e.message}}
async function browserExtract(){const stop=busy($("bout2"),"Opening page…","Extracting readable text and links.");try{const d=await api("/api/browser/extract","POST",{url:$("burl").value,screenshot:$("bshot").checked});stop();if(d.ok===false||d.engine==="unavailable"){$("bout2").innerHTML=`<p class=bad>⚠️ ${/playwright|pip|executable|chromium/i.test(d.error||"")?"Ei feature ekhon server-e chalu nai — link paste kore Chat/Research-e jiggesh korun.":"Could not open this page. "+esc(d.error||"")}</p><p class=mut>${esc(d.rescue||"Check the URL/connection and retry.")}</p>`;return}$("bout2").innerHTML=`<p class=mut>Engine: ${esc(d.engine)}${d.status?` · HTTP ${esc(d.status)}`:""}</p>${d.title?`<h3>${esc(d.title)}</h3>`:""}<p>${esc(d.text||"No readable text found on this page.")}</p>`+linksHTML(d.links)+(d.screenshot?`<p class=mut>Screenshot saved: ${esc(d.screenshot)}</p>`:"") +(d.rescue&&!/playwright|pip|executable|chromium/i.test(d.rescue)?`<p class=mut>${esc(d.rescue)}</p>`:"")}catch(e){stop();$("bout2").textContent=/playwright|pip|executable|chromium/i.test(e.message||"")?"Ei feature ekhon server-e chalu nai — link paste kore Chat/Research-e jiggesh korun.":"Error: "+e.message}}
async function loadBuilderExtras(){try{const t=await api("/api/builder/templates-v2");$("tpl").innerHTML=t.templates.map(x=>`<p>📐 <b>${esc(x.name)}</b> (${x.blocks.length} blocks) <button class=ghost data-act="applyTpl" data-arg="${esc(x.id)}">Use template</button></p>`).join("");window._tpls=t.templates;const p=await api("/api/projects");$("plist").innerHTML=p.projects.map(x=>`<p>📁 ${esc(x.name)} [${esc(x.kind)}] <a href="/api/projects/${x.id}/export">Export zip</a></p>`).join("")}catch(e){}}
async function saveProject(){await api("/api/projects","POST",{name:$("pname").value||$("wname").value,kind:"website",data:{hero:$("wh").value}});render()}
async function buildSite(){try{const d=await api("/api/builder/website","POST",{name:$("wname").value,blocks:[{type:"hero",heading:$("wh").value,text:$("wt").value,button:"Contact us"},{type:"features",heading:"Why us",text:$("wf").value},{type:"cta",heading:"Ready?",text:"Get in touch today.",button:"Start"}]});$("wout").innerHTML=`Built: <a href="${esc(d.preview)}" target="_blank">Preview</a> · <a href="${esc(d.download)}">Download HTML</a>`}catch(e){$("wout").textContent="Error: "+e.message}}
async function buildApp(){try{const d=await api("/api/builder/app","POST",{name:$("aname").value,description:$("adesc").value,kind:$("akind").value});$("aout").innerHTML=`Generated ${d.files.join(", ")} · <a href="${esc(d.download)}">Download zip</a>`}catch(e){$("aout").textContent="Error: "+e.message}}
async function makePdf(){const d=await api("/api/documents/pdf","POST",{title:$("pt").value,content:$("pc").value});$("pdfout").innerHTML=`Created ${esc(d.path)} (${d.size} bytes) <a href="${esc(d.download)}">Download</a>`}
async function readPdf(){const f=$("pdf").files[0];const fd=new FormData();fd.append("file",f);const r=await fetch("/api/documents/pdf/read",{method:"POST",headers:{"X-CSRF-Token":csrf()},body:fd});const d=await r.json();$("pdfout").textContent=d.text||JSON.stringify(d)}
async function loadIntegrations2(){try{const e=await api("/api/email/status");const _eb=$("emailSendBtn");if(_eb)_eb.disabled=!e.configured;$("em").innerHTML=`Configured: <b>${e.configured?"yes":"no — sending is disabled until SMTP is set up"}</b> host=${esc(e.host)||"-"} user=${esc(e.user)||"-"}<br><span class=mut>${esc(e.setup)}</span>`;const m=await api("/api/mcp/servers");$("mcplist").innerHTML=m.servers.map(s=>`<p><b>${esc(s.name)}</b> ${esc(s.command)} ${esc(s.args)} <button class=ghost data-act="mcpTools" data-arg="${esc(s.id)}">List tools</button></p>`).join("")||"<p class=mut>No MCP servers registered</p>"}catch(e){}}
async function emailTest(){const d=await api("/api/email/test","POST",{});$("eout").textContent=JSON.stringify(d,null,2)}
async function emailSend(){if(!confirm(t("Send this email?")))return;try{const d=await api("/api/email/send","POST",{to:$("eto").value,subject:$("esub").value,body:$("ebody").value,confirm:true});$("eout").textContent=JSON.stringify(d)}catch(e){$("eout").textContent=e.message}}
async function socialDraft(){const d=await api("/api/social/drafts","POST",{platform:$("splat").value,content:$("scon").value});$("sout2").textContent="Draft saved: "+d.id+" (publish manually / connect official API)"}
async function mcpAdd(){await api("/api/mcp/servers","POST",{name:$("mname").value,command:$("mcmd").value,args:$("margs").value});render()}
async function mcpTools(id){if(!confirm(t("Run this MCP server to list tools?")))return;try{const d=await api(`/api/mcp/servers/${id}/tools?confirm=true`,"POST",{});alert(JSON.stringify(d,null,2))}catch(e){alert(e.message)}}
/* ===== Freefall-like free voice chat (browser Web Speech API, no key, no cost) ===== */
/*VOICE-CORE-START*/
function detectSpeechLang(text){const x=String(text||"");if(/[\u0980-\u09FF]/.test(x))return"bn-BD";if(/[\u0900-\u097F]/.test(x))return"hi-IN";if(/[\u0600-\u06FF]/.test(x))return"ur-PK";return"en-US"}
function cleanSpeechText(text){return String(text||"").replace(/```[\s\S]*?```/g," ").replace(/!\[([^\]]*)\]\([^)]*\)/g,"$1").replace(/\[([^\]]+)\]\([^)]*\)/g,"$1").replace(/https?:\/\/\S+/g," ").replace(/[#*_`>~|]/g," ").replace(/\s+/g," ").trim()}
function chunkSpeech(text,max){max=max||220;const clean=cleanSpeechText(text);if(!clean)return[];const parts=clean.match(/[^.!?।؟\n]+[.!?।؟]?/g)||[clean];const out=[];let cur="";for(const p0 of parts){let p=p0.trim();if(!p)continue;while(p.length>max){const cut=Math.max(p.lastIndexOf(" ",max),p.lastIndexOf("،",max));const at=cut>40?cut:max;if(cur){out.push(cur);cur=""}out.push(p.slice(0,at).trim());p=p.slice(at).trim()}if(cur&&cur.length+p.length+1>max){out.push(cur);cur=p}else cur=cur?cur+" "+p:p}if(cur)out.push(cur);return out.filter(Boolean)}
function stripWakePhrase(text){return String(text||"").replace(/^\s*(hey\s+|hi\s+|ok\s+)?(ai\s+life\s+rescue|life\s+rescue|rescue)[\s,!:.-]*/i,"").trim()}
/*VOICE-CORE-END*/
const _voice={handsFree:false,listening:false,speaking:false,rec:null,finalText:"",silenceTimer:null,restartTimer:null,restarts:0,lastReply:"",lastInputVoice:false,manualStop:false};
let _voiceChat=false; /* legacy flag kept in sync for any old checks */
function voicePref(k,d){try{return localStorage.getItem(k)||d}catch(e){return d}}
function voiceSetPref(k,v){try{localStorage.setItem(k,v)}catch(e){}}
function voiceRecognitionCtor(){return window.SpeechRecognition||window.webkitSpeechRecognition||null}
function voiceSupported(){return !!voiceRecognitionCtor()&&("speechSynthesis" in window)}
function voiceRecLang(){const sel=$("voiceLangSel");const v=(sel&&sel.value)||voicePref("alr_voice_lang","auto");if(v&&v!=="auto")return v;return{bn:"bn-BD",hi:"hi-IN",ur:"ur-PK"}[LANG]||"en-US"}
function voiceReplyOn(){const sel=$("voiceReplySel");return((sel&&sel.value)||voicePref("alr_voice_reply","1"))==="1"}
function voiceRate(){const sel=$("voiceRateSel");const r=parseFloat((sel&&sel.value)||voicePref("alr_voice_rate","1"));return isFinite(r)?Math.min(1.4,Math.max(0.7,r)):1}
function voiceSetStatus(state,msg){const st=$("voiceStatus"),orb=$("voiceOrb");if(st){st.textContent=msg;st.dataset.state=state}if(orb){orb.dataset.state=state;orb.textContent=state==="listening"?"🔴":state==="speaking"?"🔊":state==="thinking"?"⏳":"🎙";orb.setAttribute("aria-pressed",_voice.handsFree?"true":"false")}}
function voiceLive(text){const el=$("voiceLive");if(el)el.textContent=text||""}
function voiceInitPanel(){const l=$("voiceLangSel"),r=$("voiceReplySel"),sp=$("voiceRateSel");if(l){l.value=voicePref("alr_voice_lang","auto");l.addEventListener("change",()=>{voiceSetPref("alr_voice_lang",l.value);if(_voice.listening){voiceStopListening();setTimeout(()=>voiceStartListening(_voice.handsFree),250)}})}if(r){r.value=voicePref("alr_voice_reply","1");r.addEventListener("change",()=>voiceSetPref("alr_voice_reply",r.value))}if(sp){sp.value=voicePref("alr_voice_rate","1");sp.addEventListener("change",()=>voiceSetPref("alr_voice_rate",sp.value))}if(!voiceSupported())voiceSetStatus("off","Voice not supported in this browser — use Chrome/Edge. Typing works.");else voiceSetStatus(_voice.handsFree?"listening":"off",_voice.handsFree?"Listening… speak now":"OFF — tap the mic, then just speak");try{if("speechSynthesis" in window)speechSynthesis.getVoices()}catch(e){}}
function voicePickVoice(lang){try{const vs=speechSynthesis.getVoices()||[];const pre=lang.slice(0,2).toLowerCase();return vs.find(v=>(v.lang||"").toLowerCase()===lang.toLowerCase())||vs.find(v=>(v.lang||"").toLowerCase().startsWith(pre))||null}catch(e){return null}}
function voiceStopSpeaking(){try{if("speechSynthesis" in window)speechSynthesis.cancel()}catch(e){}_voice.speaking=false}
function voiceSpeak(text,force,onDone){const chunks=chunkSpeech(text);if(!chunks.length||!("speechSynthesis" in window)){if(onDone)onDone();return}if(!force&&!voiceReplyOn()){if(onDone)onDone();return}voiceStopSpeaking();_voice.speaking=true;voiceSetStatus("speaking","Speaking… tap mic to interrupt");let i=0;const next=()=>{if(!_voice.speaking){return}if(i>=chunks.length){_voice.speaking=false;if(onDone)onDone();return}const u=new SpeechSynthesisUtterance(chunks[i++]);u.lang=detectSpeechLang(u.text);const v=voicePickVoice(u.lang);if(v)u.voice=v;u.rate=voiceRate();u.onend=next;u.onerror=next;try{speechSynthesis.speak(u)}catch(e){next()}};next()}
function voiceAfterSpeech(){if(_voice.handsFree&&page==="Chat"&&!_chatBusy){voiceSetStatus("listening","Listening… speak now");setTimeout(()=>voiceStartListening(true),300)}else voiceSetStatus("off","OFF — tap the mic, then just speak")}
function voiceOnReply(reply){if(reply)_voice.lastReply=String(reply);const wasVoice=_voice.lastInputVoice;_voice.lastInputVoice=false;if(!reply)return;if(_voice.handsFree){voiceSpeak(reply,false,voiceAfterSpeech)}else if(wasVoice&&voiceReplyOn())voiceSpeak(reply,false,()=>voiceSetStatus("off","OFF — tap the mic, then just speak"))}
function voiceOnChatError(){_voice.lastInputVoice=false;if(_voice.handsFree&&page==="Chat"){voiceSetStatus("listening","Reply failed — listening again, try once more");setTimeout(()=>voiceStartListening(true),600)}}
function voiceSubmit(){clearTimeout(_voice.silenceTimer);const text=stripWakePhrase(_voice.finalText);_voice.finalText="";voiceLive(text?("You: "+text):"");if(!text){if(_voice.handsFree)voiceStartListening(true);return}const msg=$("msg");if(!msg)return;msg.value=text;_voice.lastInputVoice=true;voiceStopListening();voiceSetStatus("thinking","Thinking…");sendChat()}
function voiceArmSilence(){clearTimeout(_voice.silenceTimer);_voice.silenceTimer=setTimeout(()=>{if(_voice.finalText.trim())voiceSubmit()},1600)}
function voiceStartListening(handsFree){const SR=voiceRecognitionCtor();if(!SR){alert(t("Voice input not supported in this browser — use Chrome/Edge. Text works."));return}if(_voice.listening||_chatBusy)return;voiceStopSpeaking();_voice.manualStop=false;_voice.finalText="";const r=new SR();_voice.rec=r;r.lang=voiceRecLang();r.continuous=!!handsFree;r.interimResults=true;r.maxAlternatives=1;
 r.onstart=()=>{_voice.listening=true;voiceSetStatus("listening",handsFree?"Listening… speak now (auto-sends when you pause)":"Listening… speak, text will appear in the box")};
 r.onresult=e=>{_voice.restarts=0;let interim="";for(let i=e.resultIndex;i<e.results.length;i++){const tr=e.results[i][0].transcript;if(e.results[i].isFinal)_voice.finalText+=tr+" ";else interim+=tr}const shown=(_voice.finalText+interim).trim();voiceLive(shown?("🎧 "+shown):"");const msg=$("msg");if(msg&&shown)msg.value=shown;if(handsFree&&_voice.finalText.trim())voiceArmSilence()};
 r.onerror=e=>{_voice.listening=false;const err=e&&e.error;if(err==="not-allowed"||err==="service-not-allowed"){voiceStopAll();voiceSetStatus("off","Mic blocked — allow microphone permission, then tap mic again");toast("Microphone permission blocked","bad");return}if(err==="audio-capture"){voiceStopAll();voiceSetStatus("off","No microphone found — check your mic, then tap again");return}if(err==="aborted"||_voice.manualStop)return;if(handsFree&&_voice.handsFree&&page==="Chat"&&_voice.restarts<8){_voice.restarts++;voiceSetStatus("listening","Listening… speak now");clearTimeout(_voice.restartTimer);_voice.restartTimer=setTimeout(()=>voiceStartListening(true),500)}else if(!handsFree)voiceSetStatus("off","Mic error ("+(err||"unknown")+") — tap mic to retry")};
 r.onend=()=>{_voice.listening=false;if(_voice.manualStop)return;if(handsFree&&_voice.handsFree&&page==="Chat"&&!_voice.speaking&&!_chatBusy&&!_voice.finalText.trim()){clearTimeout(_voice.restartTimer);_voice.restartTimer=setTimeout(()=>voiceStartListening(true),400)}else if(!handsFree){if(_voice.finalText.trim()){const msg=$("msg");if(msg)msg.value=stripWakePhrase(_voice.finalText);_voice.finalText=""}voiceSetStatus("off","OFF — tap the mic, then just speak")}};
 try{r.start()}catch(e){_voice.listening=false;voiceSetStatus("off","Mic busy — tap mic to retry")}}
function voiceStopListening(){_voice.manualStop=true;clearTimeout(_voice.silenceTimer);clearTimeout(_voice.restartTimer);if(_voice.rec){try{_voice.rec.stop()}catch(e){}_voice.rec=null}_voice.listening=false}
function voiceStopAll(){_voice.handsFree=false;_voiceChat=false;voiceStopListening();voiceStopSpeaking();voiceLive("");voiceSetStatus("off","OFF — tap the mic, then just speak")}
function voiceStop(){voiceStopAll();toast("Voice stopped")}
function voiceChat(){if(!voiceSupported()){alert(t("Voice input not supported in this browser — use Chrome/Edge. Text works."));return}if(_voice.speaking){voiceStopSpeaking();if(!_voice.handsFree){_voice.handsFree=true;_voiceChat=true}voiceStartListening(true);return}_voice.handsFree=!_voice.handsFree;_voiceChat=_voice.handsFree;if(_voice.handsFree){voiceLive("");voiceStartListening(true)}else voiceStopAll()}
function voiceIn(){if(!voiceSupported()){alert(t("Voice input not supported in this browser — use Chrome/Edge. Text works."));return}if(_voice.speaking)voiceStopSpeaking();voiceStartListening(_voice.handsFree)}
function voiceOut(){if(_voice.speaking){voiceStopSpeaking();voiceAfterSpeech();return}let tx=_voice.lastReply;if(!tx){const bubbles=document.querySelectorAll("#hist .bubble.assistant .msgBody");if(bubbles.length)tx=bubbles[bubbles.length-1].innerText}if(!tx){alert(t("No reply to read yet"));return}voiceSpeak(tx,true,voiceAfterSpeech)}
document.addEventListener("keydown",e=>{if((e.ctrlKey||e.metaKey)&&e.shiftKey&&(e.key==="V"||e.key==="v")){e.preventDefault();if(page==="Chat")voiceChat()}});

async function makeImage(){$("iout").innerHTML="<span class=spin></span> Generating…";try{const d=await api("/api/studio/image","POST",{prompt:$("ip").value,style:$("istyle").value,width:1024,height:1024});$("iout").innerHTML=`<p class=mut>${esc(d.engine)}</p><img class=preview src="${esc(d.download)}"><p><a href="${esc(d.download)}">Download PNG</a></p>`}catch(e){$("iout").textContent=e.message}}
async function makeAiImage(){$("iout").innerHTML="<span class=spin></span> Generating AI image (free tier can take a while)…";try{const d=await api("/api/studio/image-ai","POST",{prompt:$("ip").value,model:$("aimodel").value,width:1024,height:1024});$("iout").innerHTML=`<p class=mut>${esc(d.engine)}</p><img class=preview src="${esc(d.download)}"><p><a href="${esc(d.download)}">Download image</a></p>`}catch(e){$("iout").textContent=e.message}}
async function makeVideo(){$("vout").innerHTML="<span class=spin></span> Rendering…";try{const d=await api("/api/studio/video","POST",{title:$("vt").value||"Slideshow",scenes:$("vscenes").value.split("\n").filter(Boolean)});$("vout").innerHTML=d.ok?`<p class=mut>${esc(d.engine)}</p><video class=preview controls src="${esc(d.download)}"></video><p><a href="${esc(d.download)}">Download MP4</a></p>`:`<span class=bad>${esc(d.error)}</span>`}catch(e){$("vout").textContent=e.message}}
async function searchMem(){const d=await api("/api/memory/search?q="+encodeURIComponent($("mq").value));$("mout").textContent=d.results.map(r=>`[${r.relevance}] ${r.key}: ${r.value}`).join("\n")||"No relevant memory"}
async function runVoiceCmd(){const tx=$("vcmd").value;let d=await api("/api/voice/command","POST",{transcript:tx});if(d.needs_confirm&&confirm(t("Sensitive action. Confirm?")))d=await api("/api/voice/command","POST",{transcript:tx,confirm:true});$("out").textContent=`[${d.intent}] ${d.result}`}
function voiceCmd(){const SR=window.SpeechRecognition||window.webkitSpeechRecognition;if(!SR){alert(t("Voice not supported — use Chrome/Edge or type command."));return}const r=new SR();r.lang=voiceRecLang();r.onresult=e=>{$("vcmd").value=e.results[0][0].transcript;runVoiceCmd()};r.start()}
async function addContact(){try{await api("/api/emergency/contacts","POST",{name:$("ecn").value,phone:$("ecp").value,relation:$("ecr").value});toast("✅ Contact saved");render()}catch(e){toast("⚠️ Could not save contact: "+e.message,"bad");alert(e.message)}}
let _delArm=null;async function delContact(id){const btn=document.querySelector(`[data-act="delContact"][data-arg="${CSS.escape(String(id))}"]`);const st=$("ecStatus");if(_delArm!==String(id)){_delArm=String(id);if(btn){btn.textContent="⚠️ Confirm delete?";btn.classList.add("act")}if(st)st.textContent=t("Tap Confirm delete to remove this contact.");setTimeout(()=>{if(_delArm===String(id)){_delArm=null;if(btn){btn.textContent="Delete";btn.classList.remove("act")}if(st)st.textContent=""}},6000);return}_delArm=null;if(btn){btn.disabled=true;btn.textContent="Deleting…"}try{const d=await api("/api/emergency/contacts/"+encodeURIComponent(id)+"?confirm=true","DELETE");toast("✅ Contact deleted");await render()}catch(e){if(/not found|already be deleted/i.test(e.message)){toast("✅ Contact already deleted");await render();return}toast("⚠️ Delete failed: "+e.message,"bad");if(st)st.textContent="⚠️ Delete failed: "+e.message;if(btn){btn.disabled=false;btn.textContent="Delete"}}}
(async()=>{const _sh=location.pathname.match(/^\/share\/([A-Za-z0-9_-]+)$/);
 if(_sh){try{const r=await fetch("/api/v11/shared/"+_sh[1]);const d=await r.json();
  $("nav").innerHTML="";$("ollama").textContent="Read-only shared conversation";
  $("main").innerHTML=r.ok?`<div class="card chatCard"><h2>${esc(d.title)}</h2><p class=mut>${esc(d.note)}</p><div class=chatHist>${d.messages.map(x=>`<div class="bubble ${x.role==="user"?"user":"assistant"}"><div class=who>${esc(x.role)} · ${esc(fmtTime(x.created))}</div><div class=msgBody>${mdSafe(x.content)}</div></div>`).join("")}</div></div>`
   :`<div class=card><h2>Link not found</h2><p class=mut>This share link is invalid or was revoked.</p></div>`;
 }catch(e){$("main").innerHTML="<div class=card>Could not load shared conversation.</div>"}return}
 if(localStorage.getItem("alr_theme")==="light")document.body.classList.add("light");themeLabel();if(!LANGS.includes(LANG))LANG="en";applyLang();const ok=await showAuth();if(ok){nav();render()}translateDOM()})();
function themeLabel(){const b=document.querySelector("[data-act=\"toggleTheme\"]");if(b){const light=document.body.classList.contains("light");b.textContent=light?"🌙 Dark":"☀ Light";b.setAttribute("aria-pressed",light)}}function toggleTheme(){const on=document.body.classList.toggle("light");localStorage.setItem("alr_theme",on?"light":"dark");themeLabel();toast(on?"Light theme":"Dark theme")}
async function plannerOverview(){const d=await api("/api/planner/overview");$("pout").textContent=`Today ${d.date}: ${d.today.schedules.length} scheduled, ${d.counts.open} open tasks\nWeek: ${d.week.schedules.length} scheduled\n`+d.today.open_tasks.map(t=>`• ${t.title} (${t.status} ${t.progress}%)`).join("\n")}
async function fileAsk(){try{$("faout").textContent="Reading…";const d=await api("/api/files/ask","POST",{path:$("fap").value,question:$("faq").value});$("faout").textContent=`[${d.mode}${d.real_ai?"":" — not real AI"}]\n`+d.answer}catch(e){$("faout").textContent=e.message}}
function taskGo(arg){try{sessionStorage.setItem("alr_task",arg)}catch(e){}page="Chat";nav();render()}
async function setupDone(){try{localStorage.setItem("alr_wiz_dismissed_"+((CURRENT_USER&&CURRENT_USER.username)||""),"1")}catch(e){}await api("/api/v113/setup-complete","POST",{});render()}
async function setupDismiss(){try{localStorage.setItem("alr_wiz_dismissed_"+((CURRENT_USER&&CURRENT_USER.username)||""),"1")}catch(e){}try{await api("/api/v113/setup-complete","POST",{})}catch(e){}render()}
function setupRecheck(){render()}
async function clearMem(){if(!confirm("Delete ALL saved memory?"))return;await api("/api/v11/memory/clear?confirm=true","POST",{});render()}
async function clearChat(){if(!confirm(t("Clear your conversation history?")))return;await api("/api/chat/clear","POST",{confirm:true});render()}
async function wfCreate(){try{const d=await api("/api/v9/workflows","POST",{name:$("wfn").value||"My workflow",trigger_type:"manual",steps:[{action:"create_task",args:{title:$("wft").value||"Workflow task"}},{action:"log",args:{message:"workflow ran"},condition:"previous_ok"}]});$("wfout").innerHTML="<p>✅ Workflow created</p>"+readableHTML(d)}catch(e){$("wfout").textContent="Error: "+e.message}}
async function wfList(){try{const d=await api("/api/v9/workflows");let html="<p class=mut>Workflows (listing only — nothing executed)</p>"+readableHTML(d.workflows);for(const w of d.workflows){const r=await api(`/api/v9/workflows/${w.id}/runs`);html+=`<p><b>History · ${esc(w.name)}</b>: ${esc(r.runs.map(x=>x.status).join(", ")||"no runs yet")}</p>`}$("wfout").innerHTML=html}catch(e){$("wfout").textContent="Error: "+e.message}}
async function sysHealth(){try{const d=await api("/api/v9/system/health");$("wfout").innerHTML="<h3>System health</h3>"+readableHTML(d)}catch(e){$("wfout").textContent="Error: "+e.message}}

async function recOpen(platform){try{const g=await api("/api/v115/recovery/"+platform);const done=new Set(g.progress.done);
 $("recGuide").innerHTML=`<div class="card"><h2>${esc(g.icon)} ${esc(g.name)} — guided recovery</h2>
 <p class=mut>${esc(g.honest_limit)}</p>
 <h3>🔗 Official links only</h3>${g.official_links.map(l=>`<p><a href="${esc(l.url)}" target="_blank" rel="noopener noreferrer">${esc(l.label)}</a><br><small class=mut>${esc(l.url)}</small></p>`).join("")}
 <h3>Before you start</h3>${g.before.map(x=>`<p>• ${esc(x)}</p>`).join("")}
 <h3>Steps (do these on the official page/app)</h3>${g.steps.map((x,i)=>`<p><b>${i+1}.</b> ${esc(x)}</p>`).join("")}
 <h3>After you are back in</h3>${g.after.map(x=>`<p>• ${esc(x)}</p>`).join("")}
 <h3>✅ Checklist (${g.progress.completed}/${g.progress.total})</h3>
 ${g.checklist.map(c=>`<p><label><input type="checkbox" ${done.has(c.id)?"checked":""} data-act="recToggle" data-arg="${esc(platform)}" data-arg2="${esc(c.id)}"> ${esc(c.label)}</label></p>`).join("")}
 <p class=mut>Progress is saved in your account. Never enter a password or code here.</p>
 <button class=ghost data-act="recReset" data-arg="${esc(platform)}">Reset checklist</button></div>`;
 $("recGuide").scrollIntoView({behavior:"smooth"})}catch(e){alert(e.message)}}
async function recToggle(platform,item){const el=document.querySelector(`[data-act="recToggle"][data-arg2="${item}"]`);
 try{await api("/api/v115/recovery/"+platform+"/checklist","POST",{item:item,done:!!(el&&el.checked)});recOpen(platform)}catch(e){alert(e.message);recOpen(platform)}}
async function recReset(platform){try{await api("/api/v115/recovery/"+platform+"/reset","POST",{});render()}catch(e){alert(e.message)}}

async function apiForm(p,fd){const r=await fetch(p,{method:"POST",headers:{"X-CSRF-Token":csrf()},body:fd});const d=await r.json().catch(()=>({}));if(!r.ok)throw new Error(d.detail||r.status);return d}
function fileB64(input){return new Promise((res,rej)=>{const f=input.files[0];if(!f)return res("");const r=new FileReader();r.onload=()=>res(r.result);r.onerror=rej;r.readAsDataURL(f)})}
function mediaOut(el,d){el.innerHTML=d.ok?`<p>✅ Done (${esc(d.engine||"")}) <a href="${esc(d.download)}">Download</a></p>`:`<p>⛔ ${esc(d.error||"Failed")}</p>`}
async function emDraft(){try{const d=await api("/api/v115/safety/emergency-draft","POST",{situation:$("emsit").value,location_text:$("emloc").value});
 $("emout").innerHTML=`<p><a href="${esc(d.call.tel)}" class="emergencyLink">📞 ${esc(d.call.label)}</a></p><p>${esc(d.message_draft_en)}</p><p>${esc(d.message_draft_bn)}</p>${d.location_share_steps.map(x=>`<p>• ${esc(x)}</p>`).join("")}`}catch(e){alert(e.message)}}
async function scamCheck(){try{const d=await api("/api/v115/safety/scam-check","POST",{text:$("scamText").value});
 $("scamOut").innerHTML=`<p><b>${esc(d.verdict)}</b> (risk score ${d.score}/100)</p>${d.signals.map(x=>`<p>⚠ ${esc(x)}</p>`).join("")}${d.advice.map(x=>`<p>• ${esc(x)}</p>`).join("")}<p class=mut>${esc(d.honest_limit)}</p>`}catch(e){alert(e.message)}}
async function pwCheck(){const pw=$("pwTest").value;$("pwTest").value="";const classes=[/[a-z]/,/[A-Z]/,/\d/,/[^A-Za-z0-9]/].filter(r=>r.test(pw)).length;let score=0;const tips=[];if(pw.length>=16)score+=2;else if(pw.length>=12)score+=1;else tips.push("Kom pokkhe 12 character din (16+ hole valo) — 4-ta alada word-er passphrase valo.");if(classes>=3)score+=1;else tips.push("Choto boro hater okkhor, number ar symbol mishan.");if(/password|qwerty|123456|bangladesh|dhaka/i.test(pw)){score=0;tips.push("Eta khub common pattern — attacker-ra age eta try kore.")}if(/(.)\1\1/.test(pw))tips.push("Ek-i character bar bar (aaa) bad din.");if(/(012|123|234|345|456|567|678|789|abc|bcd|cde)/i.test(pw))tips.push("123/abc type sequence bad din.");score=Math.max(0,Math.min(4,score));const label=["Khub durbol","Durbol","Majhari","Shoktishali","Khub shoktishali"][score];if(score>=3&&!tips.length)tips.push("Valo. Protek account-e alada password din, two-factor chalu korun.");$("pwOut").innerHTML=`<p><b>${label}</b> (${score}/4) · ${pw.length} character</p>`+tips.map(t=>`<p class=mut>• ${esc(t)}</p>`).join("")+`<p class=mut>Ei check apnar browser-ei hoise — password server-e pathano hoy nai.</p>`}
async function safetyToggle(item){const el=document.querySelector(`[data-act="safetyToggle"][data-arg="${item}"]`);
 try{await api("/api/v115/safety/checklist","POST",{item:item,done:!!(el&&el.checked)});render()}catch(e){alert(e.message)}}
async function docAdd(){try{await api("/api/v115/safety/documents","POST",{name:$("docName").value,doc_type:$("docType").value||"document",expiry_date:$("docDate").value,remind_days:Number($("docRemind").value||30)});render()}catch(e){alert(e.message)}}
async function docDel(id){if(!confirm("Delete this reminder?"))return;try{await api("/api/v115/safety/documents/"+id+"?confirm=true","DELETE");render()}catch(e){alert(e.message)}}
function bnVoiceTest(){try{const u=new SpeechSynthesisUtterance("আসসালামু আলাইকুম। এটি বাংলা ভয়েস পরীক্ষা।");u.lang="bn-BD";speechSynthesis.speak(u);toast("Speaking Bangla test — if silent/wrong, install a Bangla voice (see notes)")}catch(e){alert(e.message)}}
async function videoMaker(){try{$("vmOut").textContent="Rendering…";const b64=await fileB64($("vmPic"));
 const d=await api("/api/v115/media/video-maker","POST",{prompt:$("vmPrompt").value,image_base64:b64,seconds:Number($("vmSecs").value||5),aspect:$("vmAspect").value});mediaOut($("vmOut"),d)}catch(e){alert(e.message)}}
async function imageEdit(){try{const b64=await fileB64($("iePic"));if(!b64)return alert("Choose a picture first");
 const d=await api("/api/v115/media/image-edit","POST",{image_base64:b64,width:Number($("ieW").value||0),height:Number($("ieH").value||0),text:$("ieText").value,grayscale:$("ieGray").checked,flip_horizontal:$("ieFlip").checked});mediaOut($("ieOut"),d)}catch(e){alert(e.message)}}
function veForm(extra){const fd=new FormData();const f=$("veFile").files[0];if(!f)throw new Error("Choose a video first");fd.append("file",f);for(const k in extra)fd.append(k,extra[k]);return fd}
async function videoTrim(){try{$("veOut").textContent="Working…";mediaOut($("veOut"),await apiForm("/api/v115/media/video-trim",veForm({start:$("veStart").value,end:$("veEnd").value})))}catch(e){alert(e.message)}}
async function videoResize(){try{$("veOut").textContent="Working…";mediaOut($("veOut"),await apiForm("/api/v115/media/video-resize",veForm({aspect:"9:16"})))}catch(e){alert(e.message)}}
async function videoMute(){try{$("veOut").textContent="Working…";mediaOut($("veOut"),await apiForm("/api/v115/media/video-audio",veForm({mode:"mute"})))}catch(e){alert(e.message)}}
async function videoSubs(){try{const fd=veForm({});const s=$("veSubs").files[0];if(!s)return alert("Choose a subtitle file");fd.append("subtitles",s);$("veOut").textContent="Working…";mediaOut($("veOut"),await apiForm("/api/v115/media/video-subtitles",fd))}catch(e){alert(e.message)}}
async function videoAudio(){try{const fd=veForm({mode:"replace"});const a=$("veAudio").files[0];if(!a)return alert("Choose an audio file");fd.append("audio",a);$("veOut").textContent="Working…";mediaOut($("veOut"),await apiForm("/api/v115/media/video-audio",fd))}catch(e){alert(e.message)}}
async function videoMerge(){try{const fd=new FormData();const fs=$("veMerge").files;if(fs.length<2)return alert("Choose at least 2 videos");for(const f of fs)fd.append("files",f);$("veOut").textContent="Working…";mediaOut($("veOut"),await apiForm("/api/v115/media/video-merge",fd))}catch(e){alert(e.message)}}

/* ===== Global search v11.8 — find any feature/page (EN + Bangla keywords) ===== */
// GLOBAL SEARCH START (pure index + matcher; unit-tested via node)
const SEARCH_INDEX=[
 {title:"🛟 Account Recovery — hacked account",page:"Recovery",anchor:"Account Recovery Assistant",desc:"Gmail, Facebook, WhatsApp, Instagram, YouTube recovery guide",keys:"hacked hack recovery recover account gmail google facebook whatsapp instagram youtube locked stolen password reset উদ্ধার হ্যাক অ্যাকাউন্ট ফেসবুক জিমেইল"},
 {title:"🛡 Safety — scam / phishing checker",page:"Safety",anchor:"Scam",desc:"Check a suspicious link or message",keys:"scam phishing fake link fraud otp cheat নিরাপত্তা প্রতারণা ভুয়া লিংক"},
 {title:"🛡 Safety — password strength",page:"Safety",anchor:"Password",desc:"Test how strong a password is (never stored)",keys:"password strong strength পাসওয়ার্ড শক্তিশালী"},
 {title:"🛡 Safety — checklist, documents, emergency contacts",page:"Safety",anchor:"Safety",desc:"Digital safety checklist, document expiry, contacts, Bangla voice",keys:"checklist document expiry reminder emergency contact voice bangla নথি মেয়াদ জরুরি যোগাযোগ বাংলা ভয়েস"},
 {title:"🆘 Emergency — 999 and help numbers",page:"Emergency",anchor:"Emergency",desc:"Call 999, crisis support, first aid, my contacts",keys:"emergency 999 police ambulance fire hospital help danger জরুরি পুলিশ অ্যাম্বুলেন্স সাহায্য বিপদ"},
 {title:"⌂ Dashboard",page:"Dashboard",anchor:"",desc:"Home, health, recent activity",keys:"dashboard home start ড্যাশবোর্ড হোম"},
 {title:"💬 Chat — ask AI",page:"Chat",anchor:"",desc:"Chat, voice input, attachments, share",keys:"chat ask ai question voice talk চ্যাট জিজ্ঞেস প্রশ্ন"},
 {title:"🔎 Research — deep web research",page:"Research",anchor:"",desc:"Live search with fetched sources and citations",keys:"research search web google news গবেষণা খুঁজুন সংবাদ"},
 {title:"🤖 Agents — parallel AI team",page:"Agents",anchor:"",desc:"Run agents in parallel on a goal",keys:"agents swarm team parallel এজেন্ট দল"},
 {title:"✓ Tasks — give work",page:"Tasks",anchor:"",desc:"Create, plan and run tasks",keys:"task todo work plan কাজ"},
 {title:"✦ Skills library",page:"Skills",anchor:"",desc:"Reusable tested skills",keys:"skill skills দক্ষতা"},
 {title:"🧠 Models — Ollama / AI provider",page:"Models",anchor:"",desc:"Installed models and provider status",keys:"model ollama llama ai provider মডেল"},
 {title:"⚙ Automation — scheduler & permissions",page:"Automation",anchor:"",desc:"Schedules, permissions, computer control",keys:"automation schedule scheduler permission অটোমেশন সময়সূচী অনুমতি"},
 {title:"🌐 Browser automation",page:"Browser",anchor:"",desc:"Open pages, extract text, screenshot",keys:"browser website screenshot playwright ব্রাউজার ওয়েবসাইট"},
 {title:"🛠 Builder — website & app",page:"Builder",anchor:"",desc:"Build a website or app zip",keys:"builder website app build site বিল্ডার ওয়েবসাইট অ্যাপ বানান"},
 {title:"🎨 Studio — image & video maker",page:"Studio",anchor:"Studio",desc:"Make image, video from prompt + picture",keys:"studio image picture photo video maker prompt ছবি ভিডিও বানান স্টুডিও"},
 {title:"🎬 Studio — video edit",page:"Studio",anchor:"Video",desc:"Trim, merge, subtitles, resize 9:16, mute, replace audio",keys:"video edit trim merge subtitle resize mute audio cut ভিডিও এডিট কাটুন সাবটাইটেল"},
 {title:"🗂 Files — documents, PDF, CSV",page:"Files",anchor:"",desc:"File manager, document/PDF creator, data analyst",keys:"file files document pdf csv data upload ফাইল নথি ডেটা আপলোড"},
 {title:"💾 Memory",page:"Memory",anchor:"",desc:"Save and search memories",keys:"memory remember স্মৃতি মনে রাখুন"},
 {title:"🔌 Integrations — email, social, MCP",page:"Integrations",anchor:"",desc:"Email SMTP, social drafts, MCP plugins",keys:"integration email social mcp ইমেইল সোশ্যাল"},
 {title:"🧰 Tools — CV builder",page:"Tools",anchor:"CV builder",desc:"Make a CV from your own details, nothing invented",keys:"cv resume job biodata সিভি রেজুমে চাকরি"},
 {title:"🧰 Tools — invoice maker",page:"Tools",anchor:"Invoice",desc:"Invoice with items, tax, discount, total",keys:"invoice bill receipt payment ইনভয়েস বিল"},
 {title:"🧰 Tools — study planner + quiz",page:"Tools",anchor:"Study planner",desc:"Exam plan and quiz from your notes",keys:"study planner quiz exam পড়াশোনা পরীক্ষা কুইজ"},
 {title:"🧰 Tools — medicine reminder",page:"Tools",anchor:"Medicine",desc:"Medicine times reminder (not medical advice)",keys:"medicine reminder dose health ওষুধ মনে করিয়ে"},
 {title:"🧰 Tools — expense tracker",page:"Tools",anchor:"Expense",desc:"Track spending by category",keys:"expense tracker money spending খরচ টাকা হিসাব"},
 {title:"🧰 Tools — meeting notes summary",page:"Tools",anchor:"Meeting",desc:"Key points, decisions, action items",keys:"meeting notes summary action মিটিং নোট সারাংশ"},
 {title:"⚡ Fast mode — slow reply fix",page:"Tools",anchor:"Fast mode",desc:"llama3.2:3b default, why replies are late",keys:"slow late speed fast model llama দেরি ধীর দ্রুত"},
 {title:"❓ Help / FAQ + onboarding",page:"Help",anchor:"Help",desc:"Getting started checklist and answers",keys:"help faq onboarding start guide সাহায্য শুরু গাইড"},
 {title:"📦 Export my data + feedback",page:"Help",anchor:"Export",desc:"Download JSON export, local feedback form",keys:"export download data feedback backup রপ্তানি ডেটা মতামত"},
 {title:"🧰 Tools — habit tracker",page:"Tools",anchor:"Habit tracker",desc:"Daily habits, check-in, streak",keys:"habit tracker streak daily অভ্যাস ধারাবাহিক"},
 {title:"🧰 Tools — prayer time",page:"Tools",anchor:"Prayer time",desc:"Offline Fajr Dhuhr Asr Maghrib Isha calculation",keys:"prayer namaz salah fajr maghrib isha নামাজ ওয়াক্ত ফজর মাগরিব"},
 {title:"🧰 Tools — weather",page:"Tools",anchor:"Weather",desc:"Weather links, needs internet, no fake forecast",keys:"weather forecast rain আবহাওয়া বৃষ্টি"},
 {title:"🧰 Tools — currency converter",page:"Tools",anchor:"Currency",desc:"Convert with a manual rate you type",keys:"currency converter dollar taka exchange rate মুদ্রা ডলার টাকা রেট"},
 {title:"🧰 Tools — QR maker",page:"Tools",anchor:"QR maker",desc:"Make a QR code from text or link",keys:"qr code maker কিউআর কোড"},
 {title:"🧰 Tools — PDF merge / split",page:"Tools",anchor:"PDF merge",desc:"Join PDFs or extract pages",keys:"pdf merge split join pages পিডিএফ জোড়া ভাগ"},
 {title:"🧰 Tools — image compress",page:"Tools",anchor:"Image compress",desc:"Shrink photo size, resize",keys:"image compress photo resize ছবি ছোট কমপ্রেস"},
 {title:"🧰 Tools — notes + to-do",page:"Tools",anchor:"Notes",desc:"Quick notes and to-do list",keys:"notes todo list reminder নোট কাজের তালিকা"},
 {title:"🧰 Tools — Pomodoro timer",page:"Tools",anchor:"Pomodoro",desc:"25 minute focus timer",keys:"pomodoro timer focus study পোমোডোরো টাইমার মনোযোগ"},
 {title:"🧰 Tools — BMI + age calculator",page:"Tools",anchor:"BMI",desc:"Body mass index and exact age",keys:"bmi age calculator weight height বয়স ওজন উচ্চতা"},
 {title:"🧰 Tools — unit converter",page:"Tools",anchor:"Unit converter",desc:"Length mass temperature data convert",keys:"unit converter kg mile celsius একক রূপান্তর"},
 {title:"🧰 Tools — text to speech",page:"Tools",anchor:"Text to speech",desc:"Browser voice reads your text, Bangla/English",keys:"text to speech tts voice read aloud ভয়েস পড়ুন শুনুন"},
 {title:"⚙ Settings — backup, users, language",page:"Settings",anchor:"",desc:"Backup database, invitations, security, settings",keys:"settings backup users invite language theme security সেটিংস ব্যাকআপ ভাষা"}
];
function searchFeatures(q){
 q=String(q||"").trim().toLowerCase();
 if(!q)return SEARCH_INDEX.slice(0,5);
 const toks=q.split(/\s+/).filter(Boolean);
 return SEARCH_INDEX.map(e=>{
  const title=e.title.toLowerCase(),hay=(e.title+" "+e.page+" "+e.desc+" "+e.keys).toLowerCase();
  let score=0;
  for(const t of toks){if(title.includes(t))score+=5;else if(hay.includes(t))score+=2;else return null}
  if(title.startsWith(q))score+=3;
  return {e,score};
 }).filter(Boolean).sort((a,b)=>b.score-a.score).slice(0,8).map(x=>x.e);
}
// GLOBAL SEARCH END
let _searchActive=0,_searchItems=[];
function renderSearch(){
 const inp=$("globalSearch"),box=$("searchResults");if(!inp||!box)return;
 _searchItems=searchFeatures(inp.value);_searchActive=0;
 box.innerHTML=(_searchItems.length?_searchItems.map((e,i)=>`<button type="button" role="option" aria-selected="${i===0}" class="searchItem${i===0?" active":""}" data-search-i="${i}"><b>${esc(e.title)}</b><small>${esc(e.desc)} · ${esc(tr(e.page))}</small></button>`).join("")
  :`<div class="searchEmpty">No feature found — try: hacked, scam, video, emergency</div>`);
 box.classList.remove("hidden");inp.setAttribute("aria-expanded","true");translateDOM(box);
}
function closeSearch(){const box=$("searchResults"),inp=$("globalSearch");if(box)box.classList.add("hidden");if(inp)inp.setAttribute("aria-expanded","false")}
function highlightAnchor(text){
 if(!text)return;let tries=0;
 const tick=()=>{const els=[...document.querySelectorAll("#main h2,#main h3,#main .card")];
  const el=els.find(x=>x.textContent.toLowerCase().includes(text.toLowerCase()));
  if(el){el.scrollIntoView({behavior:"smooth",block:"start"});el.classList.add("searchHighlight");setTimeout(()=>el.classList.remove("searchHighlight"),2600)}
  else if(++tries<12)setTimeout(tick,250)};
 setTimeout(tick,350);
}
function openSearchItem(i){
 const e=_searchItems[i];if(!e)return;
 closeSearch();const inp=$("globalSearch");if(inp)inp.value="";
 go(e.page);highlightAnchor(e.anchor);
}
function initGlobalSearch(){
 const inp=$("globalSearch");if(!inp||inp.dataset.ready)return;inp.dataset.ready="1";
 inp.addEventListener("input",renderSearch);
 inp.addEventListener("focus",renderSearch);
 inp.addEventListener("keydown",ev=>{
  if(ev.key==="ArrowDown"||ev.key==="ArrowUp"){ev.preventDefault();if(!_searchItems.length)return;
   _searchActive=(_searchActive+(ev.key==="ArrowDown"?1:-1)+_searchItems.length)%_searchItems.length;
   document.querySelectorAll(".searchItem").forEach((el,i)=>{el.classList.toggle("active",i===_searchActive);el.setAttribute("aria-selected",i===_searchActive)});}
  else if(ev.key==="Enter"){ev.preventDefault();openSearchItem(_searchActive)}
  else if(ev.key==="Escape"){closeSearch();inp.blur()}
 });
 $("searchResults").addEventListener("click",ev=>{const b=ev.target.closest("[data-search-i]");if(b)openSearchItem(Number(b.dataset.searchI))});
 document.addEventListener("click",ev=>{if(!ev.target.closest(".globalSearch"))closeSearch()});
 document.addEventListener("keydown",ev=>{
  if((ev.ctrlKey||ev.metaKey)&&ev.key.toLowerCase()==="k"){ev.preventDefault();inp.focus();inp.select();renderSearch()}
  else if(ev.key==="/"&&!/INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName)){ev.preventDefault();inp.focus()}
 });
}
initGlobalSearch();

/* ===== v11.7 everyday tools + v11.8 final tools + onboarding/help/feedback/export ===== */
async function renderTools(m){
 const med=await api("/api/v117/medicine").catch(()=>({reminders:[],note:""}));
 const exp=await api("/api/v117/expenses").catch(()=>({expenses:[],total:0,by_category:{}}));
 const spd=await api("/api/v117/speed").catch(()=>({note:"",tips:[]}));
 const hab=await api("/api/v118/habits").catch(()=>({habits:[]}));
 const nts=await api("/api/v118/notes").catch(()=>({notes:[]}));
 const tds=await api("/api/v118/todos").catch(()=>({todos:[]}));
 m.innerHTML=`<div class=card><h2>🌏 Translator Bangla ⇄ English</h2><textarea id=trIn placeholder="Text to translate"></textarea><select id=trDir><option value="auto">Auto detect</option><option value="bn-en">Bangla → English</option><option value="en-bn">English → Bangla</option><option value="hi-en">Hindi → English</option><option value="en-hi">English → Hindi</option><option value="ur-en">Urdu → English</option><option value="en-ur">English → Urdu</option><option value="bn-hi">Bangla → Hindi</option><option value="bn-ur">Bangla → Urdu</option></select><button class=act data-act="translateRun">Translate</button><div id=trOut></div></div><div class="card"><h2>⚡ Fast mode — why replies can be late</h2>
 <p><b>Default model: Auto · best free available.</b> ${esc(spd.note||"")}</p>
 ${(spd.tips||[]).map(x=>`<p>• ${esc(x)}</p>`).join("")}</div>
 <div class="card"><h2>📄 CV builder (free, nothing invented)</h2>
 <input id=cvName placeholder="Your name"><input id=cvTitle placeholder="Job title e.g. AI Chatbot Developer">
 <input id=cvEmail placeholder="Email"><input id=cvPhone placeholder="Phone"><input id=cvLoc placeholder="Location">
 <textarea id=cvSummary placeholder="Summary (2 lines)"></textarea>
 <textarea id=cvSkills placeholder="Skills, comma separated"></textarea>
 <textarea id=cvExp placeholder="Experience, one per line: Role | Company | Years | detail"></textarea>
 <textarea id=cvEdu placeholder="Education, one per line"></textarea>
 <input id=cvLang placeholder="Languages e.g. Bangla, English">
 <button class=act data-act="cvBuild">Build CV</button><div id=cvOut></div></div>
 <div class="card"><h2>🧾 Invoice maker</h2>
 <input id=invSeller placeholder="From (you / business)"><input id=invBuyer placeholder="To (client)">
 <input id=invCur placeholder="Currency" value="BDT">
 <textarea id=invItems placeholder="Items, one per line: Description | qty | unit price"></textarea>
 <input id=invTax type=number value="0" title="Tax %"><input id=invDisc type=number value="0" title="Discount">
 <input id=invDue type=date title="Due date">
 <button class=act data-act="invBuild">Make invoice</button><div id=invOut></div></div>
 <div class="card"><h2>📚 Study planner + quiz</h2>
 <input id=stSubject placeholder="Subject"><input id=stExam type=date title="Exam date">
 <input id=stHours type=number value="2" step="0.5" title="Hours per day">
 <textarea id=stTopics placeholder="Topics, one per line"></textarea>
 <button class=act data-act="studyPlan">Make study plan</button><div id=stOut></div>
 <textarea id=qzNotes placeholder="Paste your notes to make a quiz"></textarea>
 <button class=act data-act="quizMake">Make quiz from my notes</button><div id=qzOut></div></div>
 <div class="card"><h2>💊 Medicine reminders</h2><p class=mut>${esc(med.note||"")}</p>
 ${med.reminders.map(r=>`<p><b>${esc(r.name)}</b> ${esc(r.dose_note||"")} — ${esc((r.times_list||[]).join(", "))} · next <b>${esc(r.next_time||"")}</b> <button class=ghost data-act="medDel" data-arg="${esc(r.id)}">Delete</button></p>`).join("")||"<p class=mut>No reminders yet.</p>"}
 <input id=medName placeholder="Medicine name"><input id=medDose placeholder="Dose note (as prescribed)">
 <input id=medTimes placeholder="Times e.g. 08:00, 20:00">
 <button class=act data-act="medAdd">Add reminder</button></div>
 <div class="card"><h2>💰 Expense tracker</h2>
 <p>Total (all): <b>${esc(exp.total)}</b> · ${Object.entries(exp.by_category||{}).map(([k,v])=>`${esc(k)}: ${esc(v)}`).join(" · ")}</p>
 ${exp.expenses.slice(0,20).map(r=>`<p>${esc(r.spent_on)} — <b>${esc(r.amount)}</b> ${esc(r.category)} ${esc(r.note||"")} <button class=ghost data-act="expDel" data-arg="${esc(r.id)}">Delete</button></p>`).join("")||"<p class=mut>No expenses yet.</p>"}
 <input id=expAmt type=number step="0.01" placeholder="Amount"><input id=expCat placeholder="Category e.g. food">
 <input id=expNote placeholder="Note"><input id=expDate type=date>
 <button class=act data-act="expAdd">Add expense</button></div>
 <div class="card"><h2>📝 Meeting notes summary</h2>
 <input id=mtTitle placeholder="Meeting title">
 <textarea id=mtNotes placeholder="Paste meeting notes"></textarea>
 <button class=act data-act="meetingSum">Summarise</button><div id=mtOut></div></div>
 <div class="card"><h2>✅ Habit tracker</h2>
 ${hab.habits.map(h=>`<p><b>${esc(h.name)}</b> — today ${esc(h.today_count)}/${esc(h.target_per_day)} · 🔥 streak ${esc(h.streak_days)} day(s) <button class=ghost data-act="habitLog" data-arg="${esc(h.id)}">Done today</button> <button class=ghost data-act="habitDel" data-arg="${esc(h.id)}">Delete</button></p>`).join("")||"<p class=mut>No habits yet.</p>"}
 <input id=habName placeholder="Habit e.g. Read 20 minutes"><input id=habTarget type=number value="1" title="Times per day">
 <button class=act data-act="habitAdd">Add habit</button></div>
 <div class="card"><h2>🕌 Prayer time (offline calculation)</h2>
 <p class=mut>Approximate solar calculation — verify with your local mosque. Bangladesh-e sadharonoto Hanafi — nijer elaka onujayi check korun. Default location dhora hoy nai: nijer elakar latitude/longitude boshan (example Chattogram 22.3569, 91.7832; Dhaka 23.8103, 90.4125).</p>
 <input id=prLat type=number step="0.0001" value="" autocomplete="off" placeholder="Latitude (e.g. 23.8103)" title="Latitude"><input id=prLon type=number step="0.0001" value="" autocomplete="off" placeholder="Longitude (e.g. 90.4125)" title="Longitude">
 <input id=prDate type=date title="Date">
 <select id=prAsr><option value="1">Asr: Shafi'i (factor 1)</option><option value="2" selected>Asr: Hanafi (factor 2)</option></select>
 <button class=act data-act="prayerCalc">Calculate prayer times</button><div id=prOut></div></div>
 <div class="card"><h2>🌦 Weather</h2>
 <p class=mut>Weather needs live internet — no forecast is faked offline.</p>
 <input id=wxCity autocomplete="off" value="" placeholder="City (e.g. Dhaka)">
 <button class=act data-act="weatherShow">Weather links</button><div id=wxOut></div></div>
 <div class="card"><h2>💱 Currency converter (manual rate)</h2>
 <input id=cuAmt type=number step="0.01" placeholder="Amount">
 <input id=cuFrom placeholder="From e.g. USD" value="USD"><input id=cuTo placeholder="To e.g. BDT" value="BDT">
 <input id=cuRate type=number step="0.0001" placeholder="Rate YOU type: 1 USD = ? BDT">
 <button class=act data-act="currencyConv">Convert</button><div id=cuOut></div></div>
 <div class="card"><h2>🔳 QR maker</h2>
 <textarea id=qrText placeholder="Text or link for QR code"></textarea>
 <button class=act data-act="qrMake">Make QR code</button><div id=qrOut></div></div>
 <div class="card"><h2>📑 PDF merge / split</h2>
 <p>Merge: <input id=pdfMergeFiles type=file accept="application/pdf" multiple>
 <button class=act data-act="pdfMerge">Merge PDFs</button></p>
 <p>Split: <input id=pdfSplitFile type=file accept="application/pdf">
 <input id=pdfPages placeholder="Pages e.g. 1-3,5">
 <button class=act data-act="pdfSplit">Extract pages</button></p><div id=pdfOut></div></div>
 <div class="card"><h2>🗜 Image compress</h2>
 <input id=icFile type=file accept="image/*">
 <input id=icQuality type=number value="70" title="Quality 10-95">
 <input id=icWidth type=number value="1600" title="Max width px">
 <button class=act data-act="imgCompress">Compress image</button><div id=icOut></div></div>
 <div class="card"><h2>🗒 Notes</h2>
 ${nts.notes.map(n=>`<p><b>${esc(n.title||"(no title)")}</b> ${esc(n.body||"")} <button class=ghost data-act="noteDel" data-arg="${esc(n.id)}">Delete</button></p>`).join("")||"<p class=mut>No notes yet.</p>"}
 <input id=ntTitle placeholder="Note title"><textarea id=ntBody placeholder="Note text"></textarea>
 <button class=act data-act="noteAdd">Save note</button></div>
 <div class="card"><h2>☑ To-do list</h2>
 ${tds.todos.map(t=>`<p><label><input type="checkbox" ${t.done?"checked":""} data-act="todoToggle" data-arg="${esc(t.id)}"> ${t.done?"<s>":""}<b>${esc(t.title)}</b>${t.done?"</s>":""}</label> ${esc(t.due_date||"")} <button class=ghost data-act="todoDel" data-arg="${esc(t.id)}">Delete</button></p>`).join("")||"<p class=mut>No to-dos yet.</p>"}
 <input id=tdTitle placeholder="To-do"><input id=tdDue type=date title="Due date">
 <button class=act data-act="todoAdd">Add to-do</button></div>
 <div class="card"><h2>🍅 Pomodoro timer</h2>
 <p style="font-size:2em" id=pomoClock>25:00</p>
 <input id=pomoMins type=number value="25" title="Minutes">
 <button class=act data-act="pomoStart">Start focus</button>
 <button class=ghost data-act="pomoStop">Stop</button><div id=pomoOut></div></div>
 <div class="card"><h2>⚖ BMI + 🎂 age calculator</h2>
 <input id=bmiW type=number step="0.1" placeholder="Weight kg"><input id=bmiH type=number step="0.1" placeholder="Height cm">
 <button class=act data-act="bmiCalc">Calculate BMI</button><div id=bmiOut></div>
 <input id=ageBirth type=date title="Birth date">
 <button class=act data-act="ageCalc">Calculate age</button><div id=ageOut></div></div>
 <div class="card"><h2>📐 Unit converter</h2>
 <input id=unVal type=number step="any" placeholder="Value">
 <input id=unFrom placeholder="From e.g. km / kg / c / gb">
 <input id=unTo placeholder="To e.g. mile / lb / f / mb">
 <button class=act data-act="unitConv">Convert unit</button><div id=unOut></div></div>
 <div class="card"><h2>🔊 Text to speech (browser voice)</h2>
 <textarea id=ttsText placeholder="Type text to hear it read aloud"></textarea>
 <select id=ttsLang><option value="bn-BD">Bangla</option><option value="en-US">English</option></select>
 <button class=act data-act="ttsSpeak">▶ Speak</button>
 <button class=ghost data-act="ttsStop">Stop</button>
 <p class=mut>Uses your browser voice — quality depends on voices installed in your browser.</p></div>`}
async function renderHelp(m){
 const ob=await api("/api/v117/onboarding").catch(()=>({steps:[],done:[],completed:0,total:0}));
 const hp=await api("/api/v117/help").catch(()=>({faq:[],note:""}));
 const fb=await api("/api/v117/feedback").catch(()=>({feedback:[]}));
 m.innerHTML=`<div class="card"><h2>🧭 Onboarding (${ob.completed}/${ob.total})</h2>
 ${ob.steps.map(s=>`<p><label><input type="checkbox" ${ob.done.includes(s.id)?"checked":""} data-act="onboardToggle" data-arg="${esc(s.id)}"> <b>${esc(s.label)}</b></label><br><span class=mut>${esc(s.detail)}</span></p>`).join("")}
 <p class=mut>Language: header বাংলা/English button · Theme: header ☀/🌙 dark-light button. Both are remembered.</p></div>
 <div class="card"><h2>❓ Help / FAQ</h2>
 ${hp.faq.map(f=>`<h3>${esc(f.q)}</h3><p>${esc(f.a)}</p>`).join("")}<p class=mut>${esc(hp.note||"")}</p></div>
 <div class="card"><h2>📦 Export my data</h2>
 <p>Download your expenses, medicine reminders, feedback, document reminders, contacts and memory as JSON. No passwords/tokens included.</p>
 <a class="act" href="/api/v117/export" download>⬇ Export my data (JSON)</a>
 <p class=mut>Full backup: Settings → Backup database.</p></div>
 <div class="card"><h2>💬 Feedback</h2>
 <input id=fbKind placeholder="Kind e.g. bug / idea / praise">
 <textarea id=fbMsg placeholder="Your feedback"></textarea>
 <button class=act data-act="fbSend">Save feedback locally</button><div id=fbOut></div>
 ${fb.feedback.slice(0,10).map(f=>`<p class=mut>${esc(fmtTime(f.created))} [${esc(f.kind)}] ${esc(f.message)}</p>`).join("")}</div>`}
function preOut(id,text,note){$(id).innerHTML=`<pre>${esc(text)}</pre>${note?`<p class=mut>${esc(note)}</p>`:""}`}
async function cvBuild(){try{const d=await api("/api/v117/cv","POST",{name:$("cvName").value,title:$("cvTitle").value,email:$("cvEmail").value,phone:$("cvPhone").value,location:$("cvLoc").value,summary:$("cvSummary").value,skills:$("cvSkills").value,experience:$("cvExp").value,education:$("cvEdu").value,languages:$("cvLang").value});window._cvText=d.markdown||"";const _cvNote=((d.tips||[]).join(" ")+" "+(d.note||"")).trim();$("cvOut").innerHTML=`<div class="card"><div class=mdOut>${mdSafe(d.markdown)}</div><p><button class=ghost data-act="cvCopy">Copy</button> <button class=ghost data-act="cvDownload">Download .md</button></p>${_cvNote?`<p class=mut>${esc(_cvNote)}</p>`:""}</div>`}catch(e){alert(e.message)}}
function cvCopy(){if(navigator.clipboard)navigator.clipboard.writeText(window._cvText||"");toast("CV copied")}
function cvDownload(){const _b=new Blob([window._cvText||""],{type:"text/markdown"});const _a=document.createElement("a");_a.href=URL.createObjectURL(_b);_a.download="cv.md";_a.click();setTimeout(()=>URL.revokeObjectURL(_a.href),2000)}
async function invBuild(){try{const items=$("invItems").value.split("\n").filter(x=>x.trim()).map(l=>{const p=l.split("|").map(x=>x.trim());return{description:p[0]||"",qty:Number(p[1]||1),unit_price:Number(p[2]||0)}});const d=await api("/api/v117/invoice","POST",{seller:$("invSeller").value,buyer:$("invBuyer").value,currency:$("invCur").value,items,tax_percent:Number($("invTax").value||0),discount:Number($("invDisc").value||0),due_date:$("invDue").value});preOut("invOut",d.text,d.note)}catch(e){alert(e.message)}}
async function studyPlan(){try{const d=await api("/api/v117/study/plan","POST",{subject:$("stSubject").value,exam_date:$("stExam").value,hours_per_day:Number($("stHours").value||2),topics:$("stTopics").value});preOut("stOut",d.plan.map(p=>`${p.date} (day ${p.day}, ${p.hours}h): ${p.focus}`).join("\n"),`${d.days_left} days left · ${d.total_hours} total hours. ${d.note}`)}catch(e){alert(e.message)}}
async function quizMake(){try{const d=await api("/api/v117/study/quiz","POST",{notes:$("qzNotes").value,count:5});$("qzOut").innerHTML=d.questions.map((q,i)=>`<p><b>Q${i+1}.</b> ${esc(q.question)} <button class=ghost data-act="quizAns" data-arg="${i}">Show answer</button> <span id="qzA${i}" class="hidden"><b>${esc(q.answer)}</b></span></p>`).join("")+`<p class=mut>${esc(d.note)}</p>`}catch(e){alert(e.message)}}
function quizAns(i){const el=$("qzA"+i);if(el)el.classList.remove("hidden")}
async function medAdd(){try{await api("/api/v117/medicine","POST",{name:$("medName").value,dose_note:$("medDose").value,times:$("medTimes").value.split(",").map(x=>x.trim()).filter(Boolean)});render()}catch(e){alert(e.message)}}
async function medDel(id){if(!confirm("Delete this reminder?"))return;await api("/api/v117/medicine/"+id+"?confirm=true","DELETE");render()}
async function expAdd(){try{await api("/api/v117/expenses","POST",{amount:Number($("expAmt").value),category:$("expCat").value,note:$("expNote").value,spent_on:$("expDate").value});render()}catch(e){alert(e.message)}}
async function expDel(id){if(!confirm("Delete this expense?"))return;await api("/api/v117/expenses/"+id+"?confirm=true","DELETE");render()}
async function meetingSum(){try{const d=await api("/api/v117/meeting/summary","POST",{title:$("mtTitle").value,notes:$("mtNotes").value});preOut("mtOut",d.markdown,d.note)}catch(e){alert(e.message)}}
async function onboardToggle(step){const el=document.querySelector(`[data-act="onboardToggle"][data-arg="${step}"]`);try{await api("/api/v117/onboarding","POST",{step,done:!!(el&&el.checked)});render()}catch(e){alert(e.message)}}
async function fbSend(){try{const d=await api("/api/v117/feedback","POST",{kind:$("fbKind").value||"general",message:$("fbMsg").value,page});$("fbOut").innerHTML=`<p class=ok>${esc(d.note)}</p>`;setTimeout(render,900)}catch(e){alert(e.message)}}


/* ===== v11.8 final free tools ===== */
function dlB64(d){const a=document.createElement("a");a.href="data:application/octet-stream;base64,"+d.data_base64;a.download=d.filename;a.click()}
async function habitAdd(){try{await api("/api/v118/habits","POST",{name:$("habName").value,target_per_day:Number($("habTarget").value||1)});render()}catch(e){alert(e.message)}}
async function habitLog(id){try{await api("/api/v118/habits/"+id+"/log","POST",{count:1});render()}catch(e){alert(e.message)}}
async function habitDel(id){if(!confirm("Delete this habit?"))return;await api("/api/v118/habits/"+id+"?confirm=true","DELETE");render()}
async function noteAdd(){try{await api("/api/v118/notes","POST",{title:$("ntTitle").value,body:$("ntBody").value});render()}catch(e){alert(e.message)}}
async function noteDel(id){if(!confirm("Delete this note?"))return;await api("/api/v118/notes/"+id+"?confirm=true","DELETE");render()}
async function todoAdd(){try{await api("/api/v118/todos","POST",{title:$("tdTitle").value,due_date:$("tdDue").value});render()}catch(e){alert(e.message)}}
async function todoToggle(id){try{await api("/api/v118/todos/"+id+"/toggle","POST",{});render()}catch(e){alert(e.message)}}
async function todoDel(id){if(!confirm("Delete this to-do?"))return;await api("/api/v118/todos/"+id+"?confirm=true","DELETE");render()}
async function prayerCalc(){const _lat=$("prLat").value.trim(),_lon=$("prLon").value.trim();if(!_lat||!_lon||isNaN(Number(_lat))||isNaN(Number(_lon))||Math.abs(Number(_lat))>90||Math.abs(Number(_lon))>180){alert("Age nijer elakar latitude/longitude boshan (example Dhaka 23.8103, 90.4125)");return}try{const d=await api("/api/v118/prayer","POST",{latitude:Number(_lat),longitude:Number(_lon),on_date:$("prDate").value,asr_factor:Number($("prAsr").value)});$("prOut").innerHTML=Object.entries(d.times).map(([k,v])=>`<p><b>${esc(k)}</b>: ${esc(v||"—")}</p>`).join("")+`<p class=mut>${esc(d.date)} · ${esc(d.note)}</p>`}catch(e){alert(e.message)}}
async function weatherShow(){try{const d=await api("/api/v118/weather?city="+encodeURIComponent($("wxCity").value));$("wxOut").innerHTML=`<p class=mut>${esc(d.note)}</p>`+d.links.map(l=>`<p><a href="${esc(l.url)}" target="_blank" rel="noopener">${esc(l.label)}</a></p>`).join("")}catch(e){alert(e.message)}}
async function currencyConv(){try{const d=await api("/api/v118/currency","POST",{amount:Number($("cuAmt").value),from_currency:$("cuFrom").value,to_currency:$("cuTo").value,rate:Number($("cuRate").value)});preOut("cuOut",`${d.amount} ${d.from_currency} = ${d.result} ${d.to_currency} (rate ${d.rate})`,d.note)}catch(e){alert(e.message)}}
async function qrMake(){try{const d=await api("/api/v118/qr","POST",{text:$("qrText").value});$("qrOut").innerHTML=`<p><img src="${d.image}" alt="QR code" style="max-width:260px"></p><p><a href="${d.image}" download="qr-code.png">⬇ Download QR PNG</a></p><p class=mut>${esc(d.note)}</p>`}catch(e){alert(e.message)}}
async function pdfMerge(){try{const fd=new FormData();const fs=$("pdfMergeFiles").files;if(fs.length<2)return alert("Choose at least 2 PDFs");for(const f of fs)fd.append("files",f);const d=await apiForm("/api/v118/pdf/merge",fd);dlB64(d);$("pdfOut").innerHTML=`<p class=ok>✅ Merged ${esc(d.pages)} pages — download started.</p>`}catch(e){alert(e.message)}}
async function pdfSplit(){try{const fd=new FormData();const f=$("pdfSplitFile").files[0];if(!f)return alert("Choose a PDF");fd.append("file",f);fd.append("pages",$("pdfPages").value||"1");const d=await apiForm("/api/v118/pdf/split",fd);dlB64(d);$("pdfOut").innerHTML=`<p class=ok>✅ Extracted pages ${esc((d.picked||[]).join(","))} — download started.</p>`}catch(e){alert(e.message)}}
async function imgCompress(){try{const fd=new FormData();const f=$("icFile").files[0];if(!f)return alert("Choose an image");fd.append("file",f);fd.append("quality",$("icQuality").value||70);fd.append("max_width",$("icWidth").value||1600);const d=await apiForm("/api/v118/image/compress",fd);dlB64(d);$("icOut").innerHTML=`<p class=ok>✅ ${esc(d.original_bytes)} → ${esc(d.size_bytes)} bytes (saved ${esc(d.saved_percent)}%) — download started.</p>`}catch(e){alert(e.message)}}
async function bmiCalc(){try{const d=await api("/api/v118/bmi","POST",{weight_kg:Number($("bmiW").value),height_cm:Number($("bmiH").value)});preOut("bmiOut",`BMI ${d.bmi} — ${d.category}`,d.note)}catch(e){alert(e.message)}}
async function ageCalc(){try{const d=await api("/api/v118/age","POST",{birth_date:$("ageBirth").value});preOut("ageOut",`${d.years} years, ${d.months} months, ${d.days} days (${d.total_days} total days)`,"")}catch(e){alert(e.message)}}
async function unitConv(){try{const d=await api("/api/v118/unit","POST",{value:Number($("unVal").value),from_unit:$("unFrom").value,to_unit:$("unTo").value});preOut("unOut",`${d.value} ${d.from_unit} = ${d.result} ${d.to_unit}`,"")}catch(e){alert(e.message)}}
let _pomoTimer=null;
function pomoStart(){pomoStop();let secs=Math.max(1,Number($("pomoMins").value||25))*60;const tick=()=>{const el=$("pomoClock");if(!el){pomoStop();return}el.textContent=String(Math.floor(secs/60)).padStart(2,"0")+":"+String(secs%60).padStart(2,"0");if(secs<=0){pomoStop();$("pomoOut").innerHTML="<p class=ok>🍅 Done! Take a 5 minute break.</p>";try{const u=new SpeechSynthesisUtterance("Focus time finished. Take a break.");speechSynthesis.speak(u)}catch(e){}return}secs--};tick();_pomoTimer=setInterval(tick,1000)}
function pomoStop(){if(_pomoTimer){clearInterval(_pomoTimer);_pomoTimer=null}}
function ttsSpeak(){try{speechSynthesis.cancel();const u=new SpeechSynthesisUtterance($("ttsText").value);u.lang=$("ttsLang").value;speechSynthesis.speak(u)}catch(e){alert(e.message)}}
function ttsStop(){try{speechSynthesis.cancel()}catch(e){}}


/* ===== v12.6 advance features ===== */
let _galAgent=null,_docId=null;
async function loadGallery(){try{const d=await api("/api/v126/agents");$("gal").innerHTML=`<div class=grid>${d.agents.map(a=>`<div class=card><h3>${esc(a.emoji)} ${esc(a.name)}</h3><p class=mut>${esc(a.desc)}</p><p class=mut>e.g. ${esc(a.example)}</p><button class=act data-act="galPick" data-arg="${esc(a.id)}">Use ${esc(a.name)}</button></div>`).join("")}</div>`}catch(e){$("gal").textContent="Error: "+e.message}}
function galPick(id){_galAgent=id;toast("Agent selected — type your message");const el=$("galMsg");if(el)el.focus();galRunBtn()}
function galRunBtn(){let b=$("galRunBtn");if(!b){b=document.createElement("button");b.id="galRunBtn";b.className="act";b.textContent="▶ Run agent";b.dataset.act="galRun";$("galMsg").after(b)}}
async function galRun(){if(!_galAgent){toast("Pick an agent first","bad");return}$("galOut").innerHTML="<span class=spin></span> Thinking…";try{const d=await api("/api/v126/agents/"+_galAgent+"/run","POST",{message:$("galMsg").value});$("galOut").innerHTML=`<p><b>${esc(d.agent)}</b> ${d.real_ai?"":"<span class=mut>(honest fallback)</span>"}</p><pre>${esc(d.reply)}</pre>`}catch(e){$("galOut").textContent="Error: "+e.message}}
async function docUpload(){const f=$("docFile").files[0];if(!f){toast("Choose a document first","bad");return}const fd=new FormData();fd.append("file",f);try{const r=await fetch("/api/v126/documents",{method:"POST",headers:{"X-CSRF-Token":csrf()},body:fd});const d=await r.json();if(!r.ok)throw new Error(d.detail||r.status);toast("Uploaded "+d.name+" ("+d.chars+" chars)");_docId=d.id;loadDocs()}catch(e){alert(e.message)}}
async function loadDocs(){try{const d=await api("/api/v126/documents");$("docList").innerHTML=d.documents.length?d.documents.map(x=>`<p>📄 <b>${esc(x.name)}</b> <span class=mut>${esc(x.kind)} · ${x.chars} chars</span> <button class=ghost data-act="docPick" data-arg="${esc(x.id)}">Select</button> <button class=act data-act="docAsk" data-arg="${esc(x.id)}">Ask</button> <button class=ghost data-act="docQaDel" data-arg="${esc(x.id)}">Delete</button></p>`).join(""):"<p class=mut>No documents yet.</p>"}catch(e){$("docList").textContent="Error: "+e.message}}
function docPick(id){_docId=id;toast("Document selected");$("docQ").focus()}
async function docAsk(id){_docId=id||_docId;if(!_docId){toast("Upload/select a document first","bad");return}$("docOut").innerHTML="<span class=spin></span> Reading your document…";try{const d=await api("/api/v126/documents/"+_docId+"/ask","POST",{question:$("docQ").value});$("docOut").innerHTML=`<p><b>${esc(d.document)}</b> <span class=mut>${d.real_ai?"real AI, grounded":"extractive excerpts (free providers busy: "+esc(d.provider_error||"limit")+" — ask again in a minute)"}</span></p><pre>${esc(d.answer)}</pre><p class=mut>Citations: ${d.citations.map(c=>"chunk "+c.chunk).join(", ")}</p>`}catch(e){$("docOut").textContent="Error: "+e.message}}
async function docQaDel(id){if(!confirm("Delete this document?"))return;await api("/api/v126/documents/"+id,"DELETE");loadDocs()}
async function keyCreate(){try{const d=await api("/api/v126/api-keys","POST",{name:$("keyName").value||"My API key"});$("keyOut").innerHTML=`<p class=ok>✅ Your key (copy now, shown once):</p><pre>${esc(d.key)}</pre><p class=mut>${esc(d.note)}</p>`;loadKeys()}catch(e){alert(e.message)}}
async function loadKeys(){try{const d=await api("/api/v126/api-keys");$("keyList").innerHTML=`<p class=mut>Limit: ${d.limit_per_hour} requests/hour per key</p>`+(d.keys.length?d.keys.map(k=>`<p>🔑 <b>${esc(k.name)}</b> <code>${esc(k.prefix)}…</code> <span class=mut>${k.revoked?"revoked":"active"} · ${k.uses} uses</span> ${k.revoked?"":`<button class=ghost data-act="keyRevoke" data-arg="${esc(k.id)}">Revoke</button>`}</p>`).join(""):"<p class=mut>No keys yet.</p>")}catch(e){$("keyList").textContent="Error: "+e.message}}
async function keyRevoke(id){if(!confirm("Revoke this key? Apps using it will stop."))return;await api("/api/v126/api-keys/"+id,"DELETE");loadKeys()}
function notifState(){const el=$("notifState");if(el)el.textContent=" Notification permission: "+(("Notification" in window)?Notification.permission:"unsupported in this browser")}
async function notifEnable(){if(!("Notification" in window)){alert("Notifications not supported in this browser");return}const p=await Notification.requestPermission();notifState();if(p==="granted")new Notification("AI LIFE RESCUE",{body:"Notifications on ✅ Reminders will pop up here while a tab is open."})}
async function remCreate(){const v=$("remAt").value;if(!v){toast("Pick date/time","bad");return}try{await api("/api/v126/reminders","POST",{title:$("remTitle").value,remind_at:new Date(v).toISOString(),repeat:$("remRepeat").value});toast("Reminder saved");loadReminders()}catch(e){alert(e.message)}}
async function loadReminders(){try{const d=await api("/api/v126/reminders");$("remList").innerHTML=d.reminders.length?d.reminders.map(r=>`<p>⏰ <b>${esc(r.title)}</b> <span class=mut>${esc(new Date(r.remind_at).toLocaleString())} · ${esc(r.repeat)}${r.done?" · done":""}</span> <button class=ghost data-act="remDel" data-arg="${esc(r.id)}">Delete</button></p>`).join(""):"<p class=mut>No reminders yet.</p>"}catch(e){$("remList").textContent="Error: "+e.message}}
async function remDel(id){await api("/api/v126/reminders/"+id,"DELETE");loadReminders()}
async function checkReminders(){try{const d=await api("/api/v126/reminders/due");for(const r of d.due){toast("⏰ "+r.title);if("Notification" in window&&Notification.permission==="granted")new Notification("⏰ "+r.title,{body:r.note||"AI LIFE RESCUE reminder"})}}catch(e){}}
setInterval(checkReminders,60000);
async function loadAnalytics(){try{const d=await api("/api/v126/admin/analytics");$("analyticsOut").innerHTML=`<p>👥 Users: <b>${d.users.total}</b> (admins ${d.users.admins}, with email ${d.users.with_email}, new 7d ${d.users.new_7d}, new 30d ${d.users.new_30d})</p><p>💬 Chats: ${d.chats.conversations} conversations · ${d.chats.messages} messages</p><p>🖼 Images: ${d.images} · Generations: ${d.generations} · Feedback: ${d.feedback}</p><p>📚 Documents: ${d.documents} · 🔑 Active API keys: ${d.api_keys_active} (${d.api_key_uses} uses) · ⏰ Open reminders: ${d.reminders}</p><p class=mut>Signups 14d: ${d.users.signups_14d.map(x=>x.date.slice(5)+":"+x.users).join(" · ")}</p><p class=mut>${esc(d.note)}</p>`}catch(e){$("analyticsOut").innerHTML="<p class=bad>"+esc(e.message)+"</p>"}}

/* ===== advance features ===== */
async function webChat(){$("v127out").innerHTML="<span class=spin></span> Searching web…";try{const d=await api("/api/v127/web-chat","POST",{message:$("v127q").value});$("v127out").innerHTML=`<pre>${esc(d.answer)}</pre>`+d.citations.map(c=>`<p class=mut>[${c.n}] <a href="${esc(c.url)}" target="_blank" rel="noopener">${esc(c.title)}</a></p>`).join("")}catch(e){$("v127out").textContent="Error: "+e.message}}
async function compareModels(){$("v127out").innerHTML="<span class=spin></span> Asking 2 free models…";try{const d=await api("/api/v127/compare","POST",{message:$("v127q").value});$("v127out").innerHTML=`<div class=grid>`+d.results.map(r=>`<div class=card><h3>${esc(r.model)}</h3><pre>${esc(r.answer||r.note)}</pre></div>`).join("")+`</div><p class=mut>${esc(d.note)}</p>`}catch(e){$("v127out").textContent="Error: "+e.message}}
async function ocrRun(){const f=$("ocrFile").files[0];if(!f){toast("Choose an image first","bad");return}$("ocrOut").innerHTML="<span class=spin></span> Reading image…";const fd=new FormData();fd.append("file",f);try{const r=await fetch("/api/v127/ocr",{method:"POST",headers:{"X-CSRF-Token":csrf()},body:fd});const d=await r.json();if(!r.ok)throw new Error(d.detail||r.status);$("ocrOut").innerHTML=`<pre>${esc(d.text)}</pre><p class=mut>Engine: ${esc(d.engine)} · ${esc(d.note)}</p>`}catch(e){$("ocrOut").textContent="Error: "+e.message}}
async function translateRun(){$("trOut").innerHTML="<span class=spin></span> Translating…";try{const d=await api("/api/v127/translate","POST",{message:$("trIn").value,direction:$("trDir").value});$("trOut").innerHTML=`<pre>${esc(d.translation)}</pre><p class=mut>${esc(d.direction)}</p>`}catch(e){$("trOut").textContent="Error: "+e.message}}
async function tplRun(){const stop=busy($("tplOut"),"Running automation template…","Free AI writing — often 10–60 seconds.");try{const d=await api("/api/v127/automation","POST",{template:$("tplSel").value,input:$("tplIn").value});stop();$("tplOut").innerHTML=`<div class=card><b>Result</b> <span class=mut>${d.real_ai?"free AI":"structure only — free AI busy"}</span><div class=mdOut>${mdSafe(d.output)}</div></div>`}catch(e){stop();$("tplOut").textContent="Error: "+e.message}}


/* ===== v12.8 Builder + ready Skills ===== */
async function loadSkillCatalog(){try{const d=await api("/api/v128/skills/catalog");const el=$("skillCat");if(el)el.innerHTML=d.skills.map(x=>`<p>✦ <b>${esc(x.name)}</b> ${x.installed?"✅ added":`<button class=ghost data-act="installSkill" data-arg="${esc(x.id)}">Add</button>`}<br><span class=mut>${esc(x.description)}</span></p>`).join("")}catch(e){}}
async function installSkills(){if(!confirm("13 ready skills add hobe. Skills pore Skills page theke remove kora jabe. Cholbe?"))return;try{const d=await api("/api/v128/skills/install","POST",{skill_id:"all"});toast("✅ "+skillsReport(d));render()}catch(e){toast("⚠️ "+e.message,"bad");alert(e.message)}}
async function installSkill(id){try{await api("/api/v128/skills/install","POST",{skill_id:id});toast("Skill added ✅");render()}catch(e){alert(e.message)}}
async function smartBuild(){if(!$("sbname").value.trim()){toast("Site name required","bad");return}const _withSkills=confirm("Website banano hobe + 13 ready skills add hobe. Skills pore Skills page theke remove kora jabe. Cholbe?\n\nOK = website + skills\nCancel = shudhu website (skills add hobe na)");const stop=busy($("sbout"),"Building your website…","Template + SEO"+(_withSkills?" + ready skills":"")+" — usually a few seconds.");try{const d=await api("/api/v128/builder/build","POST",{name:$("sbname").value,description:$("sbdesc").value,template:$("sbtpl").value,theme:$("sbtheme").value,contact:$("sbcontact").value,install_skills:_withSkills});stop();$("sbout").innerHTML=`✅ Built <b>${esc($("sbname").value)}</b> · <a href="${esc(d.preview)}" target="_blank" rel="noopener">Open preview</a> · <a href="${esc(d.download)}">Download HTML</a><p class=mut>${esc(skillsReport(d.skills))} · SEO meta added · ${esc(d.method)}</p><iframe sandbox title="Website preview" loading="lazy" src="${esc(d.preview)}" class="previewFrame"></iframe>`;toast(_withSkills?"✅ Website ready + 13 ready skills add hoyeche — Skills page theke remove kora jabe":"✅ Website ready — skills add kora hoy nai")}catch(e){stop();$("sbout").textContent="Error: "+e.message}}
function applyTpl(id){const t=(window._tpls||[]).find(x=>x.id===id);if(!t)return;const hero=t.blocks.find(b=>b.type==="hero")||{};const feat=t.blocks.find(b=>b.type==="features")||{};$("wname").value=t.name;$("wh").value=hero.heading||"";$("wt").value=hero.text||"";$("wf").value=feat.text||"";toast("Template applied — now Build website")}

const ACTIONS={installSkills,installSkill,smartBuild,applyTpl,webChat,compareModels,ocrRun,translateRun,tplRun,galPick,galRun,docUpload,docPick,docAsk,docQaDel,keyCreate,keyRevoke,notifEnable,remCreate,remDel,loadAnalytics,habitAdd,habitLog,habitDel,noteAdd,noteDel,todoAdd,todoToggle,todoDel,prayerCalc,weatherShow,currencyConv,qrMake,pdfMerge,pdfSplit,imgCompress,bmiCalc,ageCalc,unitConv,pomoStart,pomoStop,ttsSpeak,ttsStop,cvBuild,cvCopy,cvDownload,invBuild,studyPlan,quizMake,quizAns,medAdd,medDel,expAdd,expDel,meetingSum,onboardToggle,fbSend,emDraft,scamCheck,pwCheck,safetyToggle,docAdd,docDel,bnVoiceTest,videoMaker,imageEdit,videoTrim,videoResize,videoMute,videoSubs,videoAudio,videoMerge,recOpen,recToggle,recReset,setupDone,setupRecheck,setupDismiss,taskGo,clearMem,newConv,openConv,renameConv,delConv,clearConv,suggest,removeAttach,shareConv,copyShare,revokeShare,editMsg,regenChat,copyMsg,copyCode,wfCreate,wfList,sysHealth,showTimeline,plannerOverview,fileAsk,clearChat,go,toggleNav,toggleAdv,toggleSidebar,stopChat,logout,toggleLang,toggleTheme,doAuth,authTab:mode=>showAuth(mode),delContact,addContact,sendChat,planOnly,voiceIn,voiceOut,voiceCmd,runVoiceCmd,fetchUrl,deepRes,saveRes,swarm,v8Plan,v8Run,createTask,runTask,delTask,createSkill,testSkill,runSkill,delSkill,createSched,runDue,compRun,schedBg,browserExtract,buildSite,saveProject,buildApp,makeImage,makeAiImage,makeVideo,voiceChat,voiceStop,sendFeedback,readFile,writeFile,createDoc,makePdf,readPdf,uploadCsv,searchMem,saveMem,delMem,emailTest,emailSend,socialDraft,mcpAdd,mcpTools,saveSetting,makeInvite,listUsers,exportUsersCsv,saveMyEmail,makeBackup,setPerm};
document.addEventListener("click",e=>{const el=e.target.closest("[data-act]");if(!el)return;const fn=ACTIONS[el.dataset.act];if(!fn)return;const conv=v=>v===undefined?undefined:v==="true"?true:v==="false"?false:/^-?\d+$/.test(v)?Number(v):v;fn(el.dataset.arg,conv(el.dataset.arg2))});

document.addEventListener("keydown",e=>{if(e.key==="Escape")document.body.classList.remove("navOpen")});
