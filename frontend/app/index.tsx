import React, { useMemo } from "react";
import { Text, View, StyleSheet, ScrollView, Image, TouchableOpacity } from "react-native";
import { useRouter } from "expo-router";

export default function Index() {
  const router = useRouter();

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content}>
      <View style={styles.hero}>
        <Text style={styles.heroTitle}>Your Trusted Partner for Home & HOA Services.</Text>
        <Text style={styles.heroSubtitle}>
          From repairs to upgrades — get everything your home needs, without the hassle.
        </Text>
        <View style={styles.row}>
          <TouchableOpacity style={[styles.button, styles.buttonPrimary]} onPress={() => {}}>
            <Text style={styles.buttonText}>Explore Exclusive Deals</Text>
          </TouchableOpacity>
          <TouchableOpacity style={[styles.button, styles.buttonSecondary]} onPress={() => router.push("/chat")}>
            <Text style={styles.buttonText}>Book A Demo</Text>
          </TouchableOpacity>
        </View>
        <Image source={require("../assets/images/app-image.png")} style={styles.heroImage} />
      </View>

      <View style={styles.imageGrid}>
        <Image source={require('../assets/images/react-logo.png')} style={styles.gridImg} />
        <Image source={require('../assets/images/react-logo@2x.png')} style={styles.gridImg} />
        <Image source={require('../assets/images/react-logo@3x.png')} style={styles.gridImg} />
        <Image source={require('../assets/images/adaptive-icon.png')} style={styles.gridImg} />
      </View>

      <View style={styles.section}>
        <Text style={styles.sectionHeader}>Smarter HOA Management Starts Here</Text>
        <Text style={styles.paragraph}>
          Juggling resident requests, policies, and maintenance can be overwhelming. Haply streamlines operations, reduces board workload, and enhances community satisfaction—all in one place.
        </Text>
        <Text style={styles.paragraph}>
          And with Haply Bot, your community gets friendly, 24/7 support for just $10 per home yearly.
        </Text>
        <Text style={styles.paragraph}>Residents get answers anytime. Board members get their time.</Text>
        <View style={styles.tagRow}>
          {['AI-Powered HOA Bot', 'Automated Workflow', 'HOA Exclusive Deals', 'Real-Time Updates'].map((t) => (
            <View key={t} style={styles.tag}><Text style={styles.tagText}>{t}</Text></View>
          ))}
        </View>
      </View>

      <View style={styles.metricsRow}>
        {[
          { n: '30+', l: 'Communities' },
          { n: '700+', l: 'Users' },
          { n: '100+', l: 'Businesses' },
          { n: '500+', l: 'Deals' },
        ].map((m) => (
          <View key={m.l} style={styles.metricCard}>
            <Text style={styles.metricNumber}>{m.n}</Text>
            <Text style={styles.metricLabel}>{m.l}</Text>
          </View>
        ))}
      </View>

      <View style={styles.featureGrid}>
        {[ 
          { title: 'AI-Powered HOA Bot', img: require('../assets/images/icon.png') },
          { title: 'Community Rentals & Sharing', img: require('../assets/images/partial-react-logo.png') },
          { title: 'Seamless Board Access', img: require('../assets/images/favicon.png') },
          { title: 'HOA-Tailored Home Services', img: require('../assets/images/splash-image.png') },
        ].map((f) => (
          <View key={f.title} style={styles.featureCard}>
            <Image source={f.img} style={styles.featureImg} />
            <Text style={styles.featureText}>{f.title}</Text>
          </View>
        ))}
      </View>

      <TouchableOpacity style={[styles.button, styles.buttonPrimary, { alignSelf: 'center', marginBottom: 24 }]} onPress={() => router.push("/chat")}>
        <Text style={styles.buttonText}>Open Haply Bot</Text>
      </TouchableOpacity>

      <View style={{ height: 48 }} />
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: "#0c0c0c" },
  content: { padding: 16 },
  hero: { paddingVertical: 24, alignItems: "center" },
  heroTitle: { color: "#fff", fontSize: 24, fontWeight: "700", textAlign: "center", marginBottom: 8 },
  heroSubtitle: { color: "#cfd3d8", fontSize: 14, textAlign: "center", marginBottom: 16 },
  heroImage: { width: "100%", height: 200, resizeMode: "contain", marginTop: 12 },
  row: { flexDirection: "row", gap: 12, marginTop: 8 },
  button: { paddingVertical: 12, paddingHorizontal: 16, borderRadius: 8, minWidth: 160, alignItems: 'center' },
  buttonPrimary: { backgroundColor: "#7C5CFF" },
  buttonSecondary: { backgroundColor: "#1f2937" },
  buttonText: { color: "#fff", fontWeight: "600" },
  section: { backgroundColor: "#111827", borderRadius: 12, padding: 16, marginTop: 16 },
  sectionHeader: { color: "#e5e7eb", fontSize: 18, fontWeight: "700", marginBottom: 8 },
  paragraph: { color: "#cfd3d8", fontSize: 14, marginBottom: 8 },
  tagRow: { flexDirection: 'row', flexWrap: 'wrap', gap: 8, marginTop: 8 },
  tag: { backgroundColor: '#1f2937', borderRadius: 20, paddingVertical: 6, paddingHorizontal: 12 },
  tagText: { color: '#e5e7eb', fontSize: 12 },
  metricsRow: { flexDirection: 'row', justifyContent: 'space-between', marginTop: 16 },
  metricCard: { flex: 1, backgroundColor: '#111827', marginHorizontal: 4, borderRadius: 12, padding: 12, alignItems: 'center' },
  metricNumber: { color: '#7C5CFF', fontSize: 20, fontWeight: '800' },
  metricLabel: { color: '#cfd3d8', fontSize: 12 },
  imageGrid: { flexDirection: 'row', flexWrap: 'wrap', gap: 8, marginTop: 12, justifyContent: 'center' },
  gridImg: { width: 80, height: 80, resizeMode: 'contain', backgroundColor: '#0c0c0c', borderRadius: 8 },
  featureGrid: { flexDirection: 'row', flexWrap: 'wrap', gap: 12, marginTop: 16, justifyContent: 'space-between' },
  featureCard: { width: '48%', backgroundColor: '#111827', borderRadius: 12, padding: 12, alignItems: 'center' },
  featureImg: { width: 64, height: 64, resizeMode: 'contain', marginBottom: 8 },
  featureText: { color: '#e5e7eb', fontSize: 14, textAlign: 'center' },
});