import React, { useRef, useState, useEffect } from 'react';
import { View, Text, StyleSheet, KeyboardAvoidingView, Platform, TextInput, TouchableOpacity, ScrollView, Keyboard, ActivityIndicator } from 'react-native';

const API_BASE = process.env.EXPO_PUBLIC_BACKEND_URL;

interface Message {
  role: 'user' | 'assistant';
  content: string;
}

function toErrorMessage(err: any) {
  if (!err) return 'Unknown error';
  if (typeof err === 'string') return err;
  if (err.detail) {
    if (typeof err.detail === 'string') return err.detail;
    try { return JSON.stringify(err.detail); } catch { return 'Request failed'; }
  }
  if (err.error) {
    if (typeof err.error === 'string') return err.error;
    try { return JSON.stringify(err.error); } catch { return 'Request failed'; }
  }
  if (err.message) return String(err.message);
  try { return JSON.stringify(err); } catch { return 'Request failed'; }
}

export default function ChatScreen() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const scrollRef = useRef<ScrollView>(null);

  useEffect(() => {
    scrollRef.current?.scrollToEnd({ animated: true });
  }, [messages]);

  const speak = async (_text: string) => {
    // STT skipped per user request; TTS kept but currently disabled for simplicity
    return;
  };

  const send = async () => {
    if (!input.trim() || loading) return;
    const userMsg: Message = { role: 'user', content: input.trim() };
    setMessages((prev) => [...prev, userMsg]);
    setInput('');
    Keyboard.dismiss();
    setLoading(true);

    try {
      const res = await fetch(`${API_BASE}/api/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ messages: [userMsg], stream: false }),
      });
      if (!res.ok) {
        // Try to extract a human-friendly error
        let msg = 'Chat failed';
        try {
          const j = await res.json();
          msg = toErrorMessage(j);
        } catch {
          try { msg = await res.text(); } catch { msg = 'Chat failed'; }
        }
        throw new Error(msg);
      }
      const data = await res.json();
      const assistant = data?.message ?? data?.choices?.[0]?.message?.content ?? '';
      const bot: Message = { role: 'assistant', content: assistant || 'No response' };
      setMessages((prev) => [...prev, bot]);
      await speak(bot.content);
    } catch (e: any) {
      const msg = toErrorMessage(e);
      setMessages((prev) => [...prev, { role: 'assistant', content: `Error: ${msg}` }]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <KeyboardAvoidingView
      behavior={Platform.OS === 'ios' ? 'padding' : 'height'}
      style={{ flex: 1 }}
    >
      <View style={styles.container}>
        <View style={styles.header}>
          <Text style={styles.headerTitle}>Haply Bot</Text>
          <Text style={styles.headerSub}>Ask anything about HOA & Home services</Text>
        </View>

        <ScrollView ref={scrollRef} contentContainerStyle={styles.chatArea}>
          {messages.map((m, i) => (
            <View key={i} style={[styles.bubble, m.role === 'user' ? styles.userBubble : styles.botBubble]}>
              <Text style={m.role === 'user' ? styles.userText : styles.botText}>{m.content}</Text>
            </View>
          ))}
          {loading && (
            <View style={[styles.bubble, styles.botBubble]}> 
              <ActivityIndicator color="#7C5CFF" />
            </View>
          )}
        </ScrollView>

        <View style={styles.inputRow}>
          <TouchableOpacity style={[styles.iconBtn, styles.disabledMic]} disabled>
            <Text style={{ color: '#9ca3af', fontSize: 12 }}>Mic</Text>
          </TouchableOpacity>
          <TextInput
            style={styles.input}
            value={input}
            onChangeText={setInput}
            placeholder="Type your message"
            placeholderTextColor="#9ca3af"
            multiline
            onSubmitEditing={() => { /* keep newline in multiline; no send on enter */ }}
          />
          <TouchableOpacity style={styles.sendBtn} onPress={send}>
            <Text style={styles.sendText}>Send</Text>
          </TouchableOpacity>
        </View>
      </View>
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#0c0c0c' },
  header: { paddingTop: 16, paddingHorizontal: 16, paddingBottom: 8, borderBottomWidth: StyleSheet.hairlineWidth, borderBottomColor: '#1f2937' },
  headerTitle: { color: '#fff', fontSize: 18, fontWeight: '700' },
  headerSub: { color: '#9ca3af', fontSize: 12, marginTop: 2 },
  chatArea: { padding: 16 },
  bubble: { padding: 12, borderRadius: 12, marginBottom: 8, maxWidth: '90%' },
  userBubble: { alignSelf: 'flex-end', backgroundColor: '#7C5CFF' },
  botBubble: { alignSelf: 'flex-start', backgroundColor: '#111827', borderWidth: StyleSheet.hairlineWidth, borderColor: '#1f2937' },
  userText: { color: '#fff' },
  botText: { color: '#e5e7eb' },
  inputRow: { flexDirection: 'row', alignItems: 'flex-end', padding: 12, gap: 8, borderTopWidth: StyleSheet.hairlineWidth, borderTopColor: '#1f2937' },
  input: { flex: 1, backgroundColor: '#111827', color: '#fff', borderRadius: 12, paddingHorizontal: 12, paddingVertical: 10, maxHeight: 120 },
  sendBtn: { backgroundColor: '#7C5CFF', borderRadius: 10, paddingVertical: 10, paddingHorizontal: 14 },
  sendText: { color: '#fff', fontWeight: '700' },
  iconBtn: { width: 40, height: 40, borderRadius: 8, backgroundColor: '#111827', alignItems: 'center', justifyContent: 'center' },
  disabledMic: { opacity: 0.6 },
});