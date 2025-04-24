import { useCallback, useEffect, useState } from "react";
import {
  Authenticator,
  Heading,
  ThemeProvider,
  defaultDarkModeOverride,
  useTheme,
  Button,
  Divider,
  View,
} from "@aws-amplify/ui-react";
import {
  getCurrentUser,
  fetchAuthSession,
  signInWithRedirect
} from "aws-amplify/auth";
import { Hub } from "aws-amplify/utils";
import { Amplify } from "aws-amplify";
import App from "../app";
import { AppConfig } from "../common/types";
import { AppContext } from "../common/app-context";
import { Alert, StatusIndicator } from "@cloudscape-design/components";
import { StorageHelper } from "../common/helpers/storage-helper";
import { Mode } from "@cloudscape-design/global-styles";
import "@aws-amplify/ui-react/styles.css";
import { useTranslatedConstants } from "../common/constants";
import { UserContext, userContextDefault } from "../common/user-context";

export default function AppConfigured() {
  const { tokens } = useTheme();
  const [config, setConfig] = useState<AppConfig | null>(null);
  const [error, setError] = useState<boolean | null>(null);
  const [theme, setTheme] = useState(StorageHelper.getTheme());

  const { CHATBOT_NAME } = useTranslatedConstants();

  const [userRoles, setUserRoles] = useState(userContextDefault.userRoles);
  const [userEmail, setUserEmail] = useState(userContextDefault.userEmail);

  const updateUserContext = useCallback(async (event: string) => {
    console.log(`(updateUserContext) event: ${event}`);
    if (event === "signedIn" || event === "configured") {
      if (!userRoles?.length || !userEmail) {
        try {
          const user = await getCurrentUser();
          console.log(`User: ${user}`);
          const session = await fetchAuthSession();
          const groups = session.tokens?.idToken?.payload["cognito:groups"] as string[] | undefined;
          console.log(`Groups: ${groups}`);

          if (groups) setUserRoles(groups);
          if (user?.signInDetails?.loginId) setUserEmail(user.signInDetails.loginId);
        } catch {
          setUserRoles([]);
        }
      }
    } else if (event === "signedOut") {
      setUserRoles([]);
      setUserEmail("");
    }
  }, [userRoles, userEmail]);

  useEffect(() => {
    Hub.listen("auth", (authMessage) => {
      console.log("Auth Hub Event:", authMessage);
      updateUserContext(authMessage.payload.event);
    });
    console.log(`(useEffect) userRoles: ${userRoles}`);

    Hub.listen("core", (coreMessage) => {
      console.log("[Hub:core] Full Message:", coreMessage);
    });
  }, [updateUserContext]);

  useEffect(() => {
    (async () => {
      try {
        const result = await fetch("/aws-exports.json");
        const awsExports = await result.json();
        Amplify.configure(awsExports);

        const currentConfig = awsExports as AppConfig;

        const queryString = window.location.search;
        const urlParams = new URLSearchParams(queryString);

        if (
          currentConfig?.config.auth_federated_provider?.auto_redirect &&
          urlParams.get("loginlocal") !== "true"
        ) {
          try {
            await getCurrentUser();
          } catch {
            const provider = currentConfig.config.auth_federated_provider;
            const providerParam = provider.custom
              ? { custom: provider.name }
              : provider.name;
            signInWithRedirect({ provider: providerParam });
            return;
          }
        }

        setConfig(currentConfig);
      } catch (e) {
        console.error(e);
        setError(true);
      }
    })();
  }, []);

  useEffect(() => {
    const observer = new MutationObserver((mutations) => {
      mutations.forEach((mutation) => {
        if (mutation.type === "attributes" && mutation.attributeName === "style") {
          const newValue = document.documentElement.style.getPropertyValue("--app-color-scheme");
          const mode = newValue === "dark" ? Mode.Dark : Mode.Light;
          if (mode !== theme) {
            setTheme(mode);
          }
        }
      });
    });

    observer.observe(document.documentElement, {
      attributes: true,
      attributeFilter: ["style"],
    });

    return () => observer.disconnect();
  }, [theme]);

  if (!config) {
    if (error) {
      return (
        <div style={{ height: "100%", width: "100%", display: "flex", justifyContent: "center", alignItems: "center" }}>
          <Alert header="Configuration error" type="error">
            Error loading configuration from <a href="/aws-exports.json" style={{ fontWeight: "600" }}>/aws-exports.json</a>
          </Alert>
        </div>
      );
    }
    return (
      <div style={{ height: "100%", width: "100%", display: "flex", justifyContent: "center", alignItems: "center" }}>
        <StatusIndicator type="loading">Loading</StatusIndicator>
      </div>
    );
  }

  return (
    <AppContext.Provider value={config}>
      <UserContext.Provider value={{ setUserRoles, userRoles, setUserEmail, userEmail }}>
        <ThemeProvider
          theme={{ name: "default-theme", overrides: [defaultDarkModeOverride] }}
          colorMode={theme === Mode.Dark ? "dark" : "light"}
        >
          <Authenticator
            hideSignUp={true}
            components={{
              SignIn: {
                Header: () => {
                  if (config.config.auth_federated_provider) {
                    const signInWithCustomProvider = () => {
                      const provider = config.config.auth_federated_provider;
                      const providerParam = provider?.custom
                        ? { custom: provider.name }
                        : provider?.name;
                      signInWithRedirect({ provider: providerParam });
                    };
                    return (
                      <Heading padding={`${tokens.space.xl} 0 0 ${tokens.space.xl}`} level={3}>
                        {CHATBOT_NAME}
                        <View as="div" paddingTop="1rem" paddingBottom="1rem">
                          <Button onClick={signInWithCustomProvider} variation="primary">
                            Sign in with {config.config.auth_federated_provider?.name}
                          </Button>
                        </View>
                        <Divider label="OR" />
                      </Heading>
                    );
                  } else {
                    return (
                      <Heading padding={`${tokens.space.xl} 0 0 ${tokens.space.xl}`} level={3}>
                        {CHATBOT_NAME}
                      </Heading>
                    );
                  }
                },
              },
            }}
          >
            <App />
          </Authenticator>
        </ThemeProvider>
      </UserContext.Provider>
    </AppContext.Provider>
  );
}