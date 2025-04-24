import {
  ButtonDropdownProps,
  TopNavigation,
} from "@cloudscape-design/components";
import { Mode } from "@cloudscape-design/global-styles";
import { useEffect, useState } from "react";
import { StorageHelper } from "../common/helpers/storage-helper";
// import { Auth } from "aws-amplify";
import { getCurrentUser, signOut } from "aws-amplify/auth";
import useOnFollow from "../common/hooks/use-on-follow";
import { useTranslatedConstants } from "../common/constants";

import { useTranslation } from "react-i18next";
import { LANGUAGES } from "../i18n/languages";

export default function GlobalHeader() {
  const onFollow = useOnFollow();
  const [userName, setUserName] = useState<string | null>(null);
  const [theme, setTheme] = useState<Mode>(StorageHelper.getTheme());
  const { CHATBOT_NAME } = useTranslatedConstants();
  const { i18n, t } = useTranslation();

  const changeLanguage = async (langCode: string) => {
    await i18n.changeLanguage(langCode);
    localStorage.setItem("preferredLanguage", langCode);
    // I18next does not seem to support changing the language of the page after it has been initialized.
    // See: https://github.com/i18next/react-i18next/issues/1171#issuecomment-689234418
    // Refresh the page to apply the language change.
    // Workaround: https://stackblitz.com/edit/react-o6hwkc?file=src%2FApp.js
    window.location.reload();
  };

  // useEffect(() => {
  //   (async () => {
  //     const result = await Auth.currentUserInfo();

  //     if (!result || Object.keys(result).length === 0) {
  //       Auth.signOut();
  //       return;
  //     }

  //     const userName = result?.attributes?.email;
  //     setUserName(userName);
  //   })();
  // }, []);
  useEffect(() => {
    (async () => {
      try {
        const user = await getCurrentUser();
        setUserName(user?.signInDetails?.loginId ?? null);
      } catch {
        await signOut();
      }
    })();
  }, []);

  const onChangeThemeClick = () => {
    if (theme === Mode.Dark) {
      setTheme(StorageHelper.applyTheme(Mode.Light));
    } else {
      setTheme(StorageHelper.applyTheme(Mode.Dark));
    }
  };

  // const onUserProfileClick = ({
  //   detail,
  // }: {
  //   detail: ButtonDropdownProps.ItemClickDetails;
  // }) => {
  //   if (detail.id === "signout") {
  //     Auth.signOut();
  //   }
  // };

  const onUserProfileClick = async ({
    detail,
  }: {
    detail: ButtonDropdownProps.ItemClickDetails;
  }) => {
    if (detail.id === "signout") {
      await signOut();
    }
  };

  return (
    <div
      style={{ zIndex: 1002, top: 0, left: 0, right: 0, position: "fixed" }}
      id="awsui-top-navigation"
    >
      <TopNavigation
        identity={{
          href: "/",
          logo: { src: "/images/samsung-sds-aws-logo.png", alt: { CHATBOT_NAME } + " Logo" },
        }}
        utilities={[
          {
            type: "menu-dropdown",
            text: LANGUAGES()[i18n.language].text,
            title: "Language",
            items: Object.entries(LANGUAGES()).map(([id, lang]: [string, { text: string; description: string }]) => ({
              id,
              text: lang.text,
              description: lang.description,
              disabled: i18n.language === id
            })),
            onItemClick: (e) => changeLanguage(e.detail.id),
          },
          {
            type: "button",
            text: theme === Mode.Dark ? `${t('app.theme.light-mode')}` : `${t('app.theme.dark-mode')}`,
            onClick: onChangeThemeClick,
          },
          {
            type: "button",
            text: "GitHub",
            href: "https://github.com/shkim4u/ax-on-mastery",
            external: true,
            externalIconAriaLabel: " (opens in a new tab)",
          },
          {
            type: "menu-dropdown",
            description: userName ?? "",
            iconName: "user-profile",
            onItemClick: onUserProfileClick,
            items: [
              {
                id: "signout",
                text: "Sign out",
              },
            ],
            onItemFollow: onFollow,
          },
        ]}
      />
    </div>
  );
}
