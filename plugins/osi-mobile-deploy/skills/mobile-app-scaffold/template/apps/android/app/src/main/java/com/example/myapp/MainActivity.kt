package com.example.myapp

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import com.example.myapp.ui.MainScreen
import com.example.myapp.ui.theme.AppTheme

// scaffold のエントリポイント。実プロダクトでは Navigation を差し込む想定。
class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        // targetSdk 35 以上は画面の端まで描く（edge-to-edge）が既定。バーの裏に隠れないよう、画面側で safeDrawingPadding を付ける
        enableEdgeToEdge()
        super.onCreate(savedInstanceState)
        setContent {
            AppTheme { MainScreen() }
        }
    }
}
