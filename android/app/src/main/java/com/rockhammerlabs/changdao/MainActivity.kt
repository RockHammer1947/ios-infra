package com.rockhammerlabs.changdao

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.lifecycle.viewmodel.compose.viewModel
import com.rockhammerlabs.changdao.ui.ChangDaoApp

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        val container = (application as ChangDaoApplication).container
        setContent {
            val model: ChangDaoViewModel = viewModel(factory = ChangDaoViewModel.factory(container))
            ChangDaoApp(model)
        }
    }
}
