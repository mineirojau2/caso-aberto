package dev.imaginarium.sample

import android.app.Activity
import android.os.Bundle
import android.widget.TextView
import dev.imaginarium.engine.Imaginarium

class MainActivity : Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_main)
        findViewById<TextView>(R.id.message).text = Imaginarium.hello()
    }
}
