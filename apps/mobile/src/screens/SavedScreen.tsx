import { Pressable, RefreshControl, ScrollView, Text, View } from "react-native";

import { s } from "../theme";
import type { SavedBrief } from "../lib/types";

interface Props {
  saved: SavedBrief[];
  refreshing: boolean;
  status: string | null;
  onRefresh: () => void;
  onOpen: (item: SavedBrief) => void;
  onPlan: () => void;
}

export function SavedScreen({ saved, refreshing, status, onRefresh, onOpen, onPlan }: Props) {
  return (
    <ScrollView
      contentContainerStyle={s.body}
      refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} />}
    >
      <Text style={s.h1}>Your races</Text>
      <Text style={s.muted}>
        Saved briefs stay on this phone and open without signal. Pull down to check for changes.
      </Text>
      {status && <Text style={s.muted}>{status}</Text>}
      {saved.length === 0 && <Text style={s.text}>No saved briefs yet.</Text>}
      {saved.map((item) => {
        const c = item.brief.conditions;
        return (
          <Pressable
            key={`${item.plan.date}${item.plan.start}${item.plan.venue}${item.plan.boat}`}
            style={s.card}
            onPress={() => onOpen(item)}
          >
            <Text style={s.h2}>
              {item.brief.venue.name} · {item.brief.boat.name}
            </Text>
            <Text style={s.muted}>
              {item.plan.date}, {item.plan.start}–{item.plan.end}
            </Text>
            <Text style={s.text}>
              {Math.round(c.wind_min_kt)}–{Math.round(c.wind_max_kt)} kt {c.direction_label}, gusts{" "}
              {Math.round(c.gust_max_kt)}
            </Text>
            {item.change && (
              <View style={s.change}>
                <Text style={s.text}>{item.change}</Text>
              </View>
            )}
          </Pressable>
        );
      })}
      <Pressable style={s.button} onPress={onPlan}>
        <Text style={s.buttonText}>Plan a race</Text>
      </Pressable>
    </ScrollView>
  );
}
