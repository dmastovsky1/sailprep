import { StatusBar } from "expo-status-bar";
import { useCallback, useEffect, useState } from "react";
import { ActivityIndicator, AppState, SafeAreaView, Text, View } from "react-native";

import { getBrief } from "./src/lib/api";
import { load, save } from "./src/lib/cache";
import { announce } from "./src/lib/notify";
import { planKey } from "./src/lib/plan";
import { refreshAll } from "./src/lib/refresh";
import { prune, remove, sortByRace, upsert } from "./src/lib/store";
import type { Brief, Plan, SavedBrief } from "./src/lib/types";
import { BriefScreen } from "./src/screens/BriefScreen";
import { PlanScreen } from "./src/screens/PlanScreen";
import { SavedScreen } from "./src/screens/SavedScreen";
import { s } from "./src/theme";

type Screen =
  | { name: "saved" }
  | { name: "plan" }
  | { name: "loading" }
  | { name: "brief"; plan: Plan; brief: Brief; change: string | null };

const today = () => new Date().toISOString().slice(0, 10);

export default function App() {
  const [screen, setScreen] = useState<Screen>({ name: "saved" });
  const [saved, setSaved] = useState<SavedBrief[]>([]);
  const [refreshing, setRefreshing] = useState(false);
  const [status, setStatus] = useState<string | null>(null);

  const persist = useCallback(async (list: SavedBrief[]) => {
    const next = sortByRace(prune(list, today()));
    setSaved(next);
    await save(next);
  }, []);

  const refresh = useCallback(async () => {
    setRefreshing(true);
    const current = prune(await load(), today());
    setSaved(sortByRace(current));
    const result = await refreshAll(current, getBrief);
    await persist(result.list);
    await announce(result.changes);
    setStatus(
      result.failed > 0
        ? "Offline: showing the last saved forecast."
        : `Checked ${new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}.`,
    );
    setRefreshing(false);
  }, [persist]);

  // Check saved forecasts on launch and whenever the app comes back to the foreground.
  useEffect(() => {
    refresh();
    const sub = AppState.addEventListener("change", (state) => {
      if (state === "active") refresh();
    });
    return () => sub.remove();
  }, [refresh]);

  async function openPlan(plan: Plan) {
    setScreen({ name: "loading" });
    try {
      setScreen({ name: "brief", plan, brief: await getBrief(plan), change: null });
    } catch (e) {
      setStatus(`Couldn't get that brief: ${(e as Error).message}`);
      setScreen({ name: "saved" });
    }
  }

  async function openSaved(item: SavedBrief) {
    setScreen({ name: "brief", plan: item.plan, brief: item.brief, change: item.change });
    // Opening a brief acknowledges its change note.
    if (item.change) await persist(saved.map((x) => (x === item ? { ...x, change: null } : x)));
  }

  const isSaved = (plan: Plan) => saved.some((x) => planKey(x.plan) === planKey(plan));

  return (
    <SafeAreaView style={s.screen}>
      <StatusBar style="dark" />
      <View style={{ flex: 1, paddingTop: 24 }}>
        {screen.name === "saved" && (
          <SavedScreen
            saved={saved}
            refreshing={refreshing}
            status={status}
            onRefresh={refresh}
            onOpen={openSaved}
            onPlan={() => setScreen({ name: "plan" })}
          />
        )}
        {screen.name === "plan" && (
          <PlanScreen onBack={() => setScreen({ name: "saved" })} onSubmit={openPlan} />
        )}
        {screen.name === "loading" && (
          <View style={[s.body, { alignItems: "center" }]}>
            <ActivityIndicator size="large" />
            <Text style={s.muted}>Building the brief…</Text>
          </View>
        )}
        {screen.name === "brief" && (
          <BriefScreen
            brief={screen.brief}
            change={screen.change}
            saved={isSaved(screen.plan)}
            onBack={() => setScreen({ name: "saved" })}
            onSave={() =>
              persist(upsert(saved, screen.plan, screen.brief, new Date().toISOString()))
            }
            onRemove={() => persist(remove(saved, screen.plan))}
          />
        )}
      </View>
    </SafeAreaView>
  );
}
