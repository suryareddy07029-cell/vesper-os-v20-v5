package com.vesperos.assistant.vault

import android.content.Context
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import android.util.Base64
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONObject
import java.security.KeyStore
import java.util.concurrent.TimeUnit
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec

/**
 * Hardware-backed AES-256-GCM API Key Vault using Android Keystore
 * (zero extra Gradle dependencies) + CORS-free OkHttp proxy for API calls.
 */
class SecureApiVault(context: Context) {

    private val prefs = context.getSharedPreferences("vesper_secure_vault", Context.MODE_PRIVATE)
    private val alias = "vesper_api_vault_aes256"
    private val http = OkHttpClient.Builder()
        .connectTimeout(15, TimeUnit.SECONDS)
        .readTimeout(60, TimeUnit.SECONDS)
        .build()

    private fun getOrCreateKey(): SecretKey {
        val ks = KeyStore.getInstance("AndroidKeyStore").apply { load(null) }
        val existing = ks.getKey(alias, null) as? SecretKey
        if (existing != null) return existing
        val gen = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore")
        gen.init(
            KeyGenParameterSpec.Builder(alias, KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT)
                .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
                .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
                .setKeySize(256)
                .build()
        )
        return gen.generateKey()
    }

    private fun encrypt(plain: String): String {
        val cipher = Cipher.getInstance("AES/GCM/NoPadding")
        cipher.init(Cipher.ENCRYPT_MODE, getOrCreateKey())
        val iv = cipher.iv
        val enc = cipher.doFinal(plain.toByteArray(Charsets.UTF_8))
        return Base64.encodeToString(iv, Base64.NO_WRAP) + ":" + Base64.encodeToString(enc, Base64.NO_WRAP)
    }

    private fun decrypt(payload: String): String {
        val parts = payload.split(":")
        if (parts.size != 2) return "{}"
        val iv = Base64.decode(parts[0], Base64.NO_WRAP)
        val enc = Base64.decode(parts[1], Base64.NO_WRAP)
        val cipher = Cipher.getInstance("AES/GCM/NoPadding")
        cipher.init(Cipher.DECRYPT_MODE, getOrCreateKey(), GCMParameterSpec(128, iv))
        return String(cipher.doFinal(enc), Charsets.UTF_8)
    }

    fun saveKeysJson(json: String) {
        runCatching {
            val clean = JSONObject(json).toString()
            prefs.edit().putString("keys_enc", encrypt(clean)).apply()
        }
    }

    fun loadKeysJson(): String {
        val blob = prefs.getString("keys_enc", null) ?: return "{}"
        return runCatching { decrypt(blob) }.getOrDefault("{}")
    }

    fun deleteKey(name: String) {
        runCatching {
            val obj = JSONObject(loadKeysJson())
            obj.remove(name)
            saveKeysJson(obj.toString())
        }
    }

    fun setHubUrl(url: String) {
        prefs.edit().putString("hub_url", url.trim().trimEnd('/')).apply()
    }

    fun getHubUrl(): String = prefs.getString("hub_url", "") ?: ""

    fun executeHttp(url: String, method: String, headersJson: String, body: String): String {
        val result = JSONObject()
        return try {
            val builder = Request.Builder().url(url)
            var contentType = "application/json; charset=utf-8"
            if (headersJson.isNotBlank()) {
                val hdr = JSONObject(headersJson)
                val it = hdr.keys()
                while (it.hasNext()) {
                    val k = it.next()
                    val v = hdr.optString(k)
                    if (k.equals("Content-Type", ignoreCase = true)) contentType = v
                    builder.header(k, v)
                }
            }
            val upper = method.uppercase()
            val reqBody = if (upper == "GET" || upper == "HEAD") null else body.toRequestBody(contentType.toMediaType())
            builder.method(upper, reqBody)
            http.newCall(builder.build()).execute().use { resp ->
                result.put("ok", resp.isSuccessful)
                result.put("status", resp.code)
                result.put("body", resp.body?.string() ?: "")
            }
            result.toString()
        } catch (e: Exception) {
            result.put("ok", false).put("status", 0).put("body", e.message ?: "Request failed").toString()
        }
    }

    fun downloadBase64(url: String, headersJson: String): String {
        val result = JSONObject()
        return try {
            val builder = Request.Builder().url(url).get()
            if (headersJson.isNotBlank()) {
                val hdr = JSONObject(headersJson)
                val it = hdr.keys()
                while (it.hasNext()) {
                    val k = it.next()
                    builder.header(k, hdr.optString(k))
                }
            }
            http.newCall(builder.build()).execute().use { resp ->
                val bytes = resp.body?.bytes() ?: ByteArray(0)
                result.put("ok", resp.isSuccessful)
                result.put("status", resp.code)
                result.put("base64", Base64.encodeToString(bytes, Base64.NO_WRAP))
                result.put("contentType", resp.header("Content-Type") ?: "application/octet-stream")
            }
            result.toString()
        } catch (e: Exception) {
            result.put("ok", false).put("status", 0).put("error", e.message ?: "Download failed").toString()
        }
    }
}
