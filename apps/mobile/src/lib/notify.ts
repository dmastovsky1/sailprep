import * as Notifications from "expo-notifications";

Notifications.setNotificationHandler({
  handleNotification: async () => ({
    shouldShowBanner: true,
    shouldShowList: true,
    shouldPlaySound: false,
    shouldSetBadge: false,
  }),
});

/** Tell the sailor a saved forecast moved. Asks for permission the first time. */
export async function announce(changes: string[]): Promise<void> {
  if (changes.length === 0) return;
  const { granted } = await Notifications.requestPermissionsAsync();
  if (!granted) return;
  await Notifications.scheduleNotificationAsync({
    content: {
      title: changes.length === 1 ? "Forecast changed" : `${changes.length} forecasts changed`,
      body: changes.join("\n"),
    },
    trigger: null,
  });
}
