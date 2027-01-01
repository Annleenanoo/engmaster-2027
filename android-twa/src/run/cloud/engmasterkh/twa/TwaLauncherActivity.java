package run.cloud.engmasterkh.twa;

import android.app.Activity;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.ServiceConnection;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;
import android.net.Uri;
import android.os.Binder;
import android.os.Bundle;
import android.os.Handler;
import android.os.IBinder;
import android.os.Looper;
import android.os.Parcel;
import android.os.RemoteException;
import android.view.Gravity;
import android.widget.FrameLayout;
import android.widget.ImageView;

import java.util.Arrays;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

/**
 * Lightweight, zero-dependency Trusted Web Activity (TWA) launcher for EngMaster 2027.
 * Uses Chrome Custom Tabs Service Binder IPC + Digital Asset Links (assetlinks.json)
 * to open https://engmaster-kh.cloud.run/ full-screen with 100% Chrome engine support
 * (Google Sign-In, Firestore Cloud Sync, Gemini 3.5, Microphone, HD Audio, Auto-Updates).
 */
public class TwaLauncherActivity extends Activity {
    private static final String DEFAULT_URL = "https://engmaster-kh.cloud.run/";
    private static final String ORIGIN_URL = "https://engmaster-kh.cloud.run";
    private static final String ACTION_CUSTOM_TABS_CONNECTION = "android.support.customtabs.action.CustomTabsService";
    private static final String SERVICE_DESCRIPTOR = "android.support.customtabs.ICustomTabsService";
    private static final String CALLBACK_DESCRIPTOR = "android.support.customtabs.ICustomTabsCallback";

    private static final int TX_WARMUP = 2;
    private static final int TX_NEW_SESSION = 3;
    private static final int TX_VALIDATE_RELATIONSHIP = 9;
    private static final int RELATION_HANDLE_ALL_URLS = 2;

    private static final String EXTRA_SESSION = "android.support.customtabs.extra.SESSION";
    private static final String EXTRA_LAUNCH_AS_TWA = "android.support.customtabs.extra.LAUNCH_AS_TRUSTED_WEB_ACTIVITY";
    private static final String EXTRA_TOOLBAR_COLOR = "android.support.customtabs.extra.TOOLBAR_COLOR";
    private static final String EXTRA_NAV_BAR_COLOR = "androidx.browser.customtabs.extra.NAVIGATION_BAR_COLOR";

    private static final List<String> PREFERRED_PROVIDERS = Arrays.asList(
            "com.android.chrome",
            "com.chrome.beta",
            "com.chrome.dev",
            "com.chrome.canary",
            "com.sec.android.app.sbrowser",
            "com.brave.browser",
            "com.microsoft.emmx",
            "org.mozilla.firefox"
    );

    private boolean launched = false;
    private boolean bound = false;
    private ServiceConnection serviceConnection;
    private Uri targetUri;
    private final Handler mainHandler = new Handler(Looper.getMainLooper());

    private final Binder callbackBinder = new Binder() {
        @Override
        protected boolean onTransact(int code, Parcel data, Parcel reply, int flags) throws RemoteException {
            if (code == INTERFACE_TRANSACTION) {
                reply.writeString(CALLBACK_DESCRIPTOR);
                return true;
            }
            if (code >= 2 && code <= 12) {
                try {
                    data.enforceInterface(CALLBACK_DESCRIPTOR);
                } catch (SecurityException ignored) {
                }
                if (reply != null) {
                    reply.writeNoException();
                }
                return true;
            }
            return super.onTransact(code, data, reply, flags);
        }
    };

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        // Clean pure-white splash screen with centered EngMaster 2027 logo while connecting to Chrome
        FrameLayout root = new FrameLayout(this);
        root.setBackgroundColor(0xFFFFFFFF);
        ImageView logo = new ImageView(this);
        logo.setImageResource(R.drawable.splash);
        FrameLayout.LayoutParams lp = new FrameLayout.LayoutParams(
                FrameLayout.LayoutParams.WRAP_CONTENT,
                FrameLayout.LayoutParams.WRAP_CONTENT,
                Gravity.CENTER
        );
        root.addView(logo, lp);
        setContentView(root);

        Uri incoming = getIntent() != null ? getIntent().getData() : null;
        if (incoming != null && "https".equals(incoming.getScheme()) && "engmaster-kh.cloud.run".equals(incoming.getHost())) {
            targetUri = incoming;
        } else {
            targetUri = Uri.parse(DEFAULT_URL);
        }

        launchTrustedWebActivity();
    }

    @Override
    protected void onRestart() {
        super.onRestart();
        if (launched) {
            finish();
        }
    }

    @Override
    protected void onDestroy() {
        mainHandler.removeCallbacksAndMessages(null);
        if (bound && serviceConnection != null) {
            try {
                unbindService(serviceConnection);
            } catch (Exception ignored) {
            }
            bound = false;
        }
        super.onDestroy();
    }

    private String findCustomTabsProvider() {
        PackageManager pm = getPackageManager();
        Intent serviceIntent = new Intent(ACTION_CUSTOM_TABS_CONNECTION);
        List<ResolveInfo> services = pm.queryIntentServices(serviceIntent, 0);
        if (services == null || services.isEmpty()) return null;

        Set<String> available = new HashSet<>();
        for (ResolveInfo info : services) {
            if (info.serviceInfo != null && info.serviceInfo.packageName != null) {
                available.add(info.serviceInfo.packageName);
            }
        }
        for (String pref : PREFERRED_PROVIDERS) {
            if (available.contains(pref)) return pref;
        }
        return available.iterator().next();
    }

    private void launchTrustedWebActivity() {
        final String provider = findCustomTabsProvider();
        if (provider == null) {
            openFallbackBrowser(null);
            return;
        }

        // Safety timeout in case binding takes too long on an unusual ROM
        mainHandler.postDelayed(() -> {
            if (!launched) {
                openTwaIntent(provider, false);
            }
        }, 1200);

        serviceConnection = new ServiceConnection() {
            @Override
            public void onServiceConnected(ComponentName name, IBinder service) {
                try {
                    callWarmup(service);
                    boolean sessionOk = callNewSession(service);
                    if (sessionOk) {
                        callValidateRelationship(service, Uri.parse(ORIGIN_URL));
                    }
                    openTwaIntent(provider, sessionOk);
                } catch (Exception e) {
                    openTwaIntent(provider, false);
                }
            }

            @Override
            public void onServiceDisconnected(ComponentName name) {
                bound = false;
            }
        };

        Intent bindIntent = new Intent(ACTION_CUSTOM_TABS_CONNECTION);
        bindIntent.setPackage(provider);
        try {
            bound = bindService(bindIntent, serviceConnection, Context.BIND_AUTO_CREATE);
            if (!bound) {
                openTwaIntent(provider, false);
            }
        } catch (Exception e) {
            openTwaIntent(provider, false);
        }
    }

    private void callWarmup(IBinder service) throws RemoteException {
        Parcel data = Parcel.obtain();
        Parcel reply = Parcel.obtain();
        try {
            data.writeInterfaceToken(SERVICE_DESCRIPTOR);
            data.writeLong(0L);
            service.transact(TX_WARMUP, data, reply, 0);
            reply.readException();
        } finally {
            reply.recycle();
            data.recycle();
        }
    }

    private boolean callNewSession(IBinder service) throws RemoteException {
        Parcel data = Parcel.obtain();
        Parcel reply = Parcel.obtain();
        try {
            data.writeInterfaceToken(SERVICE_DESCRIPTOR);
            data.writeStrongBinder(callbackBinder);
            service.transact(TX_NEW_SESSION, data, reply, 0);
            reply.readException();
            return reply.readInt() != 0;
        } finally {
            reply.recycle();
            data.recycle();
        }
    }

    private void callValidateRelationship(IBinder service, Uri origin) throws RemoteException {
        Parcel data = Parcel.obtain();
        Parcel reply = Parcel.obtain();
        try {
            data.writeInterfaceToken(SERVICE_DESCRIPTOR);
            data.writeStrongBinder(callbackBinder);
            data.writeInt(RELATION_HANDLE_ALL_URLS);
            data.writeInt(1);
            origin.writeToParcel(data, 0);
            data.writeInt(0); // null Bundle
            service.transact(TX_VALIDATE_RELATIONSHIP, data, reply, 0);
            reply.readException();
        } finally {
            reply.recycle();
            data.recycle();
        }
    }

    private void openTwaIntent(String provider, boolean withSession) {
        if (launched) return;
        launched = true;
        mainHandler.removeCallbacksAndMessages(null);

        Intent intent = new Intent(Intent.ACTION_VIEW, targetUri);
        intent.setPackage(provider);
        Bundle extras = new Bundle();
        extras.putBinder(EXTRA_SESSION, withSession ? callbackBinder : null);
        intent.putExtras(extras);
        intent.putExtra(EXTRA_LAUNCH_AS_TWA, true);
        intent.putExtra(EXTRA_TOOLBAR_COLOR, 0xFF1A73E8);
        intent.putExtra(EXTRA_NAV_BAR_COLOR, 0xFFFFFFFF);

        try {
            startActivity(intent);
        } catch (Exception e) {
            openFallbackBrowser(null);
        }
    }

    private void openFallbackBrowser(String pkg) {
        if (launched) return;
        launched = true;
        Intent fallback = new Intent(Intent.ACTION_VIEW, targetUri);
        if (pkg != null) fallback.setPackage(pkg);
        try {
            startActivity(fallback);
        } catch (Exception ignored) {
        }
        finish();
    }
}
