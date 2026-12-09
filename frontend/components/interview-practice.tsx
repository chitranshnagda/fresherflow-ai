"use client";

import { useEffect, useRef, useState } from "react";
import { Button } from "./ui";

const questions = {
  Behavioral: [
    "Tell me about a time you learned a new skill to finish a project. What did you do, and what changed?",
    "Describe a disagreement on a team. How did you handle it?",
  ],
  Technical: [
    "Explain how you would investigate a feature that works locally but fails after deployment.",
    "Walk through a project decision you made. What trade-offs did you consider?",
  ],
  Aptitude: [
    "A team completes 60% of a task in three days at a steady pace. How long should the whole task take?",
    "A price rises by 20% and then falls by 20%. How does the final price compare with the starting price?",
  ],
};

export function InterviewPractice() {
  const [category, setCategory] = useState<keyof typeof questions>("Behavioral");
  const [index, setIndex] = useState(0);
  const [camera, setCamera] = useState(false);
  const [pending, setPending] = useState(false);
  const [message, setMessage] = useState("");
  const video = useRef<HTMLVideoElement>(null);
  const stream = useRef<MediaStream | null>(null);
  const mounted = useRef(false);
  const question = questions[category][index];

  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
      stream.current?.getTracks().forEach((track) => track.stop());
      window.speechSynthesis?.cancel();
    };
  }, []);

  async function startCamera() {
    setPending(true);
    setMessage("");
    try {
      if (!navigator.mediaDevices?.getUserMedia) throw new Error("Camera access is unavailable in this browser.");
      const media = await navigator.mediaDevices.getUserMedia({ video: true, audio: false });
      if (!mounted.current) {
        media.getTracks().forEach((track) => track.stop());
        return;
      }
      stream.current = media;
      if (video.current) video.current.srcObject = media;
      setCamera(true);
    } catch {
      if (mounted.current) setMessage("Could not open the camera. Check camera permissions or continue without video.");
    } finally {
      if (mounted.current) setPending(false);
    }
  }

  return <section className="stack" aria-labelledby="guided-practice-title">
    <h2 id="guided-practice-title">Guided mock interview</h2>
    <label>Practice topic<select value={category} onChange={(event) => {
      setCategory(event.target.value as keyof typeof questions);
      setIndex(0);
      window.speechSynthesis?.cancel();
    }}>{Object.keys(questions).map((topic) => <option key={topic}>{topic}</option>)}</select></label>
    <div className="tool-output" role="status">{question}</div>
    <div className="actions">
      <Button type="button" onClick={() => {
        window.speechSynthesis?.cancel();
        setIndex((value) => (value + 1) % questions[category].length);
      }}>Next question</Button>
      <Button type="button" onClick={() => {
        const synth = window.speechSynthesis;
        const localVoice = synth?.getVoices().find((voice) => voice.localService && voice.lang.startsWith("en"));
        if (!localVoice) {
          setMessage("There is no offline English voice available in this browser.");
          return;
        }
        setMessage("");
        synth.cancel();
        const prompt = new SpeechSynthesisUtterance(question);
        prompt.voice = localVoice;
        prompt.lang = localVoice.lang;
        synth.speak(prompt);
      }}>Read question aloud</Button>
      {camera ? <Button type="button" onClick={() => {
        stream.current?.getTracks().forEach((track) => track.stop());
        stream.current = null;
        if (video.current) video.current.srcObject = null;
        setCamera(false);
      }}>Turn off camera</Button> :
        <Button type="button" disabled={pending} onClick={startCamera}>Enable camera preview</Button>}
    </div>
    <video ref={video} autoPlay muted playsInline hidden={!camera} aria-label="Local camera preview" />
    <p className="muted">Answer aloud at your own pace. The camera preview stays on this device. FresherFlow does not capture your microphone or record the session.</p>
    {message && <p role="status">{message}</p>}
  </section>;
}
