package dev.imaginarium.sample

import android.app.Activity
import android.content.Intent
import android.os.Bundle
import android.widget.Button
import android.widget.TextView
import dev.imaginarium.engine.Imaginarium
import dev.imaginarium.sample.bench.BenchActivity

class MainActivity : Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_main)
        findViewById<TextView>(R.id.message).text = Imaginarium.hello()
        findViewById<Button>(R.id.open_bench).setOnClickListener {
            startActivity(Intent(this, BenchActivity::class.java))
        }
    }
}
