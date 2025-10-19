// src/api/notificationService.js
import api from "./http";

export const getMyNotifications = async () => {
  const { data } = await api.get("/notifications");
  return data;
};

export const markNotificationAsRead = async (notification_id) => {
  const { data } = await api.patch(`/notifications/${notification_id}/read`, { is_read: true });
  return data;
};

export const notificationService = {
  getMyNotifications,
  markNotificationAsRead
};

export default notificationService;