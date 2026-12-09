import { StyleSheet } from "react-native";

export const colors = {
  sea: "#0b3954",
  ink: "#1b1f23",
  muted: "#5f6b76",
  line: "#d9e1e7",
  card: "#f4f7f9",
  accent: "#087e8b",
  warn: "#a15c00",
};

export const s = StyleSheet.create({
  screen: { flex: 1, backgroundColor: "#fff" },
  body: { padding: 16, gap: 12 },
  h1: { fontSize: 22, fontWeight: "700", color: colors.ink },
  h2: { fontSize: 17, fontWeight: "600", color: colors.ink },
  text: { fontSize: 15, color: colors.ink },
  muted: { fontSize: 13, color: colors.muted },
  card: { backgroundColor: colors.card, borderRadius: 10, padding: 12, gap: 4 },
  input: {
    borderWidth: 1,
    borderColor: colors.line,
    borderRadius: 8,
    paddingHorizontal: 12,
    paddingVertical: 10,
    fontSize: 15,
  },
  button: { backgroundColor: colors.sea, borderRadius: 8, padding: 12, alignItems: "center" },
  buttonText: { color: "#fff", fontWeight: "600", fontSize: 15 },
  link: { color: colors.accent, fontWeight: "600", fontSize: 15 },
  row: { flexDirection: "row", gap: 8, alignItems: "center" },
  chip: {
    borderWidth: 1,
    borderColor: colors.line,
    borderRadius: 16,
    paddingHorizontal: 10,
    paddingVertical: 6,
  },
  chipOn: { backgroundColor: colors.sea, borderColor: colors.sea },
  change: { backgroundColor: "#fff4e0", borderRadius: 8, padding: 10 },
});
