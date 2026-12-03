import { useEffect, useRef, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { ImagePlus, MessageCircle, Mic, MicOff, Send, X } from "lucide-react";
import { useTranslation } from "react-i18next";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useToast } from "@/components/ui/toast";
import { api } from "@/lib/api";

const SPEECH_LOCALES = {
  en: "en-IN",
  hi: "hi-IN",
  kn: "kn-IN",
  te: "te-IN",
  ta: "ta-IN",
};

const QUICK_PROMPTS = {
  en: ["When should I spray fungicide?", "Best fertilizer for wheat?"],
  hi: ["कीटनाशक छिड़काव कब करें?", "गेहूं के लिए कौन सा उर्वरक बेहतर है?"],
  kn: ["ಶಿಲೀಂಧ್ರನಾಶಕ ಸಿಂಪಡಣೆ ಯಾವಾಗ ಮಾಡಬೇಕು?", "ಗೋಧಿಗೆ ಉತ್ತಮ ರಸಗೊಬ್ಬರ ಯಾವುದು?"],
  te: ["పురుగుమందు ఎప్పుడు పిచికారీ చేయాలి?", "గోధుమకు మంచి ఎరువు ఏది?"],
  ta: ["பூஞ்சைக் கொல்லி எப்போது தெளிக்க வேண்டும்?", "கோதுமைக்கு சிறந்த உரம் எது?"],
};

export function ChatbotWidget() {
  const { t, i18n } = useTranslation();
  const { showToast } = useToast();
  const [open, setOpen] = useState(false);
  const [messages, setMessages] = useState([]);
  const [text, setText] = useState("");
  const [imageFile, setImageFile] = useState(null);
  const [imagePreview, setImagePreview] = useState("");
  const [sending, setSending] = useState(false);
  const [listening, setListening] = useState(false);

  const fileRef = useRef(null);
  const scrollRef = useRef(null);
  const recognitionRef = useRef(null);

  useEffect(() => {
    if (!open || messages.length > 0) return;
    api
      .get("/chat/history")
      .then((res) => {
        if (Array.isArray(res.data) && res.data.length > 0) {
          setMessages(res.data);
        }
      })
      .catch(() => {});
  }, [open]);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages, open]);

  const toggleVoice = () => {
    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRec) {
      showToast({
        title: "Voice input unavailable",
        description: "Your browser does not support Web Speech recognition.",
      });
      return;
    }
    if (listening && recognitionRef.current) {
      recognitionRef.current.stop();
      setListening(false);
      return;
    }

    const recognition = new SpeechRec();
    recognition.lang = SPEECH_LOCALES[i18n.language] || "en-IN";
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;

    recognition.onresult = (event) => {
      const transcript = event.results?.[0]?.[0]?.transcript || "";
      setText((prev) => (prev ? `${prev} ${transcript}` : transcript));
      setListening(false);
    };
    recognition.onerror = () => {
      setListening(false);
      showToast({
        title: "Microphone error",
        description: "Please allow microphone permission and try again.",
      });
    };
    recognition.onend = () => setListening(false);

    recognitionRef.current = recognition;
    setListening(true);
    recognition.start();
  };

  const handleAttach = (picked) => {
    if (!picked) return;
    if (!picked.type.startsWith("image/")) {
      showToast({ title: "Invalid image", description: "Attach a JPG, PNG, or WEBP leaf photo." });
      return;
    }
    setImageFile(picked);
    setImagePreview(URL.createObjectURL(picked));
  };

  const sendMessage = async (overrideText) => {
    const msg = (overrideText ?? text).trim();
    if (!msg || sending) return;

    const localUserTurn = {
      id: `u-${Date.now()}`,
      role: "user",
      content: msg,
      has_image: Boolean(imageFile),
      preview: imagePreview,
    };
    setMessages((prev) => [...prev, localUserTurn]);
    setText("");

    const attached = imageFile;
    setImageFile(null);
    setImagePreview("");
    setSending(true);

    try {
      const formData = new FormData();
      formData.append("message", msg);
      formData.append("language", i18n.language || "en");
      formData.append("session_id", "default");
      if (attached) {
        formData.append("file", attached);
      }

      const res = await api.post("/chat", formData, {
        timeout: 60000,
      });
      setMessages((prev) => [
        ...prev,
        { id: `a-${Date.now()}`, role: "assistant", content: res.data.reply },
      ]);
    } catch (err) {
      showToast({
        title: "Chat failed",
        description: err?.response?.data?.detail || "Could not reach KisanMitra AI.",
      });
    } finally {
      setSending(false);
    }
  };

  const quickPrompts = QUICK_PROMPTS[i18n.language] || QUICK_PROMPTS.en;

  return (
    <>
      <div className="fixed bottom-20 right-4 z-50 md:bottom-6 md:right-6">
        <Button
          type="button"
          size="lg"
          aria-label={open ? "Close KisanMitra AI assistant" : "Open KisanMitra AI assistant"}
          onClick={() => setOpen((prev) => !prev)}
          className="h-14 w-14 rounded-full p-0 shadow-xl"
        >
          {open ? <X className="h-6 w-6" /> : <MessageCircle className="h-6 w-6" />}
        </Button>
      </div>

      <AnimatePresence>
        {open && (
          <motion.section
            initial={{ opacity: 0, y: 18, scale: 0.96 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 18, scale: 0.96 }}
            aria-label="KisanMitra AI Chat"
            className="fixed bottom-36 right-3 z-50 flex h-[480px] w-[calc(100vw-1.5rem)] max-w-md flex-col overflow-hidden rounded-3xl border bg-card shadow-2xl md:bottom-24 md:right-6"
          >
            <header className="flex items-center justify-between bg-primary px-4 py-3 text-primary-foreground">
              <div>
                <h2 className="text-base font-bold">{t("chatTitle")}</h2>
                <p className="text-xs opacity-90">{t("chatSubtitle")}</p>
              </div>
              <button
                type="button"
                aria-label="Close chat"
                onClick={() => setOpen(false)}
                className="rounded-lg p-1 hover:bg-white/15"
              >
                <X className="h-5 w-5" />
              </button>
            </header>

            <div ref={scrollRef} className="flex-1 space-y-3 overflow-y-auto p-4 text-sm">
              {messages.length === 0 && (
                <div className="space-y-3 rounded-2xl bg-muted/60 p-3">
                  <p className="font-medium text-foreground">{t("chatWelcome")}</p>
                  <div className="flex flex-wrap gap-2">
                    {quickPrompts.map((qp) => (
                      <button
                        key={qp}
                        type="button"
                        onClick={() => sendMessage(qp)}
                        className="rounded-xl border bg-card px-2.5 py-1.5 text-left text-xs font-medium hover:border-primary"
                      >
                        {qp}
                      </button>
                    ))}
                  </div>
                </div>
              )}

              {messages.map((m) => (
                <div
                  key={m.id}
                  className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}
                >
                  <div
                    className={`max-w-[85%] rounded-2xl px-3.5 py-2.5 whitespace-pre-wrap ${
                      m.role === "user"
                        ? "bg-primary text-primary-foreground"
                        : "bg-muted text-foreground"
                    }`}
                  >
                    {m.preview && (
                      <img
                        src={m.preview}
                        alt="Attached crop photo"
                        className="mb-2 max-h-28 rounded-xl object-cover"
                      />
                    )}
                    {m.content}
                  </div>
                </div>
              ))}
              {sending && (
                <div className="text-xs font-medium text-muted-foreground">
                  KisanMitra is thinking...
                </div>
              )}
            </div>

            {imagePreview && (
              <div className="flex items-center gap-2 border-t bg-muted/40 px-3 py-2 text-xs">
                <img src={imagePreview} alt="Upload preview" className="h-10 w-10 rounded-lg object-cover" />
                <span className="flex-1 truncate">{imageFile?.name}</span>
                <button
                  type="button"
                  aria-label="Remove attached image"
                  onClick={() => {
                    setImageFile(null);
                    setImagePreview("");
                  }}
                  className="rounded p-1 hover:bg-muted"
                >
                  <X className="h-4 w-4" />
                </button>
              </div>
            )}

            <form
              onSubmit={(e) => {
                e.preventDefault();
                sendMessage();
              }}
              className="flex items-center gap-1.5 border-t bg-card p-2.5"
            >
              <input
                ref={fileRef}
                type="file"
                accept="image/*"
                className="hidden"
                onChange={(e) => handleAttach(e.target.files?.[0])}
              />
              <Button
                type="button"
                variant="ghost"
                size="icon"
                aria-label="Attach leaf photo"
                onClick={() => fileRef.current?.click()}
              >
                <ImagePlus className="h-5 w-5" />
              </Button>
              <Button
                type="button"
                variant={listening ? "destructive" : "ghost"}
                size="icon"
                aria-label={listening ? "Stop voice input" : "Start voice input"}
                onClick={toggleVoice}
              >
                {listening ? <MicOff className="h-5 w-5" /> : <Mic className="h-5 w-5" />}
              </Button>
              <Input
                value={text}
                onChange={(e) => setText(e.target.value)}
                placeholder={t("chatPlaceholder")}
                className="h-10 flex-1 text-sm"
              />
              <Button type="submit" size="icon" disabled={!text.trim() || sending} aria-label="Send message">
                <Send className="h-4 w-4" />
              </Button>
            </form>
          </motion.section>
        )}
      </AnimatePresence>
    </>
  );
}
