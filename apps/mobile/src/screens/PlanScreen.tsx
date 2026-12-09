import { useEffect, useState } from "react";
import { ActivityIndicator, Pressable, ScrollView, Text, TextInput, View } from "react-native";

import { getBoats, searchVenues } from "../lib/api";
import { s } from "../theme";
import type { BoatClass, Plan, Venue } from "../lib/types";

function tomorrow(): string {
  const d = new Date(Date.now() + 86_400_000);
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
}

interface Props {
  onBack: () => void;
  onSubmit: (plan: Plan) => void;
}

export function PlanScreen({ onBack, onSubmit }: Props) {
  const [boats, setBoats] = useState<BoatClass[]>([]);
  const [boat, setBoat] = useState("j70");
  const [query, setQuery] = useState("");
  const [venues, setVenues] = useState<Venue[]>([]);
  const [venue, setVenue] = useState<Venue | null>(null);
  const [date, setDate] = useState(tomorrow());
  const [start, setStart] = useState("11:00");
  const [end, setEnd] = useState("15:00");
  const [error, setError] = useState<string | null>(null);
  const [searching, setSearching] = useState(false);

  useEffect(() => {
    getBoats().then(setBoats, (e: Error) => setError(e.message));
  }, []);

  async function search() {
    setSearching(true);
    setError(null);
    try {
      setVenues(await searchVenues(query));
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setSearching(false);
    }
  }

  const valid =
    venue !== null &&
    /^\d{4}-\d{2}-\d{2}$/.test(date) &&
    /^\d{2}:\d{2}$/.test(start) &&
    /^\d{2}:\d{2}$/.test(end);

  return (
    <ScrollView contentContainerStyle={s.body} keyboardShouldPersistTaps="handled">
      <Pressable onPress={onBack}>
        <Text style={s.link}>‹ Your races</Text>
      </Pressable>
      <Text style={s.h1}>Plan a race</Text>

      <Text style={s.h2}>Venue</Text>
      <View style={s.row}>
        <TextInput
          style={[s.input, { flex: 1 }]}
          placeholder="Newport, Annapolis…"
          value={query}
          onChangeText={setQuery}
          onSubmitEditing={search}
          returnKeyType="search"
        />
        <Pressable style={s.button} onPress={search}>
          <Text style={s.buttonText}>Find</Text>
        </Pressable>
      </View>
      {searching && <ActivityIndicator />}
      {venues.map((v) => (
        <Pressable
          key={`${v.latitude},${v.longitude}`}
          style={[s.chip, venue === v && s.chipOn]}
          onPress={() => setVenue(v)}
        >
          <Text style={venue === v ? s.buttonText : s.text}>{v.name}</Text>
        </Pressable>
      ))}

      <Text style={s.h2}>Boat</Text>
      <View style={[s.row, { flexWrap: "wrap" }]}>
        {boats.map((b) => (
          <Pressable
            key={b.key}
            style={[s.chip, boat === b.key && s.chipOn]}
            onPress={() => setBoat(b.key)}
          >
            <Text style={boat === b.key ? s.buttonText : s.text}>{b.name}</Text>
          </Pressable>
        ))}
      </View>

      <Text style={s.h2}>Race day and window</Text>
      <TextInput style={s.input} value={date} onChangeText={setDate} placeholder="YYYY-MM-DD" />
      <View style={s.row}>
        <TextInput style={[s.input, { flex: 1 }]} value={start} onChangeText={setStart} />
        <Text style={s.text}>to</Text>
        <TextInput style={[s.input, { flex: 1 }]} value={end} onChangeText={setEnd} />
      </View>

      {error && <Text style={{ color: "#b00020" }}>{error}</Text>}
      <Pressable
        style={[s.button, !valid && { opacity: 0.4 }]}
        disabled={!valid}
        onPress={() =>
          venue &&
          onSubmit({
            venue: venue.name,
            lat: venue.latitude,
            lon: venue.longitude,
            boat,
            date,
            start,
            end,
          })
        }
      >
        <Text style={s.buttonText}>Get brief</Text>
      </Pressable>
    </ScrollView>
  );
}
