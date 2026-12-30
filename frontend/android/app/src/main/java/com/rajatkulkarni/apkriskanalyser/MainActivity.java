package com.rajatkulkarni.apkriskanalyser;

import android.content.Intent;
import android.os.Bundle;
import androidx.activity.EdgeToEdge;
import com.getcapacitor.BridgeActivity;

public class MainActivity extends BridgeActivity {

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        registerPlugin(ShareToScanPlugin.class);
        super.onCreate(savedInstanceState);
        EdgeToEdge.enable(this);

        // Remove any leftover temporary shared APK copies from previous interrupted runs
        ShareToScanPlugin.cleanupStaleCache(this);
        ShareToScanPlugin.handleIncomingIntent(this, getIntent());
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        setIntent(intent);
        ShareToScanPlugin.handleIncomingIntent(this, intent);
    }
}
