import type { CapacitorConfig } from '@capacitor/cli';

const config: CapacitorConfig = {
  appId: 'com.lombricero.app',
  appName: 'Lombricero',
  webDir: 'dist-micro',
  android: {
    allowMixedContent: true,
  },
  plugins: {
    SplashScreen: {
      launchShowDuration: 1500,
      backgroundColor: '#1F5C3F',
      showSpinner: false,
    },
  },
};

export default config;
