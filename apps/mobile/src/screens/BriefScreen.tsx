import { Pressable, ScrollView, Text, View } from "react-native";

import { s } from "../theme";
import type { Brief } from "../lib/types";

interface Props {
  brief: Brief;
  saved: boolean;
  change: string | null;
  onBack: () => void;
  onSave: () => void;
  onRemove: () => void;
}

function clock(iso: string): string {
  return iso.slice(11, 16);
}

export function BriefScreen({ brief, saved, change, onBack, onSave, onRemove }: Props) {
  const c = brief.conditions;
  const window = brief.hours.filter((h) => h.in_race_window);
  return (
    <ScrollView contentContainerStyle={s.body}>
      <Pressable onPress={onBack}>
        <Text style={s.link}>‹ Your races</Text>
      </Pressable>
      <Text style={s.h1}>{brief.venue.name}</Text>
      <Text style={s.muted}>
        {brief.boat.name} · {brief.date}, {brief.start.slice(0, 5)}–{brief.end.slice(0, 5)}
      </Text>
      {change && (
        <View style={s.change}>
          <Text style={s.text}>Since you saved it: {change}</Text>
        </View>
      )}

      <View style={[s.row, { flexWrap: "wrap" }]}>
        <View style={[s.card, { flexGrow: 1 }]}>
          <Text style={s.muted}>Wind</Text>
          <Text style={s.h2}>
            {Math.round(c.wind_min_kt)}–{Math.round(c.wind_max_kt)} kt
          </Text>
        </View>
        <View style={[s.card, { flexGrow: 1 }]}>
          <Text style={s.muted}>Gusts</Text>
          <Text style={s.h2}>{Math.round(c.gust_max_kt)} kt</Text>
        </View>
        <View style={[s.card, { flexGrow: 1 }]}>
          <Text style={s.muted}>From</Text>
          <Text style={s.h2}>{c.direction_label}</Text>
        </View>
      </View>

      {brief.heads_ups.length > 0 && (
        <View style={{ gap: 6 }}>
          <Text style={s.h2}>Worth knowing</Text>
          {brief.heads_ups.map((h) => (
            <Text key={h} style={s.text}>
              • {h}
            </Text>
          ))}
        </View>
      )}

      <Text style={s.h2}>Hour by hour</Text>
      {window.map((h) => (
        <View key={h.time} style={[s.row, { justifyContent: "space-between" }]}>
          <Text style={s.text}>{clock(h.time)}</Text>
          <Text style={s.text}>
            {Math.round(h.wind_speed_kt)} kt ({Math.round(h.wind_min_kt)}–
            {Math.round(h.wind_max_kt)})
          </Text>
          <Text style={s.text}>G {Math.round(h.wind_gust_kt)}</Text>
          <Text style={s.text}>{h.direction_label}</Text>
        </View>
      ))}

      <Text style={s.muted}>
        {brief.source.provider}, fetched {brief.source.fetched_at.slice(0, 16).replace("T", " ")}{" "}
        UTC. A forecast, not advice.
      </Text>
      <Pressable style={s.button} onPress={saved ? onRemove : onSave}>
        <Text style={s.buttonText}>{saved ? "Remove from phone" : "Save for offline"}</Text>
      </Pressable>
    </ScrollView>
  );
}
