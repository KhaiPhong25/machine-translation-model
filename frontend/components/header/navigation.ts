import { BookOpenText, Heart, House, List, Translate } from "@phosphor-icons/react";

export const navigationItems = [
  { href: "/", label: "Home", icon: House },
  { href: "/articles", label: "Articles", icon: BookOpenText },
  { href: "/translate", label: "Translate", icon: Translate },
  { href: "/favorites", label: "Favorites", icon: Heart },
  { href: "/history", label: "History", icon: List },
];
