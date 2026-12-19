from pathlib import Path
import sys
project = Path(sys.argv[1])
target = project / "app/src/main/java/com/example/data/firebase/FirebaseStorageRepository.kt"
if not target.exists():
    raise SystemExit(f"Missing upload repository: {target}")
source = r'''package com.example.data.firebase

import android.content.Context
import android.graphics.BitmapFactory
import android.net.Uri
import com.google.firebase.auth.FirebaseAuth
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.channels.awaitClose
import kotlinx.coroutines.launch
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.callbackFlow
import kotlinx.coroutines.flow.flowOn
import kotlinx.coroutines.withContext
import org.json.JSONObject
import java.io.ByteArrayInputStream
import java.io.ByteArrayOutputStream
import java.io.DataOutputStream
import java.io.File
import java.io.InputStream
import java.net.HttpURLConnection
import java.net.URL
import java.util.UUID

sealed interface MediaUploadState {
    data class Progress(val fraction: Float) : MediaUploadState
    data class Success(val downloadUrl: String) : MediaUploadState
    data class Error(val message: String) : MediaUploadState
}

class FirebaseStorageRepository(private val context: Context) {
    private val cloudName = "az7uzgls"
    private val uploadPreset = "socialbari_upload"

    private fun requireUserId(): String =
        FirebaseAuth.getInstance().currentUser?.uid
            ?: throw IllegalStateException("Sign in required before uploading media.")

    suspend fun uploadCompressedImage(uri: Uri, folder: String): Result<String> =
        withContext(Dispatchers.IO) {
            try {
                val uid = requireUserId()
                val bytes = compressImageUri(uri)
                    ?: return@withContext Result.failure(IllegalArgumentException("Unable to read selected image."))
                val url = uploadBytes(ByteArrayInputStream(bytes), bytes.size.toLong(),
                    folder, uid, "\${UUID.randomUUID()}.jpg", "image/jpeg") { }
                Result.success(url)
            } catch (e: CancellationException) {
                throw e
            } catch (e: Exception) {
                Result.failure(e)
            }
        }

    fun uploadMediaWithProgress(
        uri: Uri, folder: String, contentType: String, extension: String
    ): Flow<MediaUploadState> = callbackFlow {
        val uid = try { requireUserId() } catch (e: Exception) {
            trySend(MediaUploadState.Error(e.localizedMessage ?: "Sign in required."))
            close()
            return@callbackFlow
        }
        val job = launch(Dispatchers.IO) {
            try {
                val afd = context.contentResolver.openAssetFileDescriptor(uri, "r")
                val total = afd?.length?.takeIf { it > 0L } ?: -1L
                afd?.close()
                val url = context.contentResolver.openInputStream(uri)?.use { input ->
                    uploadBytes(input, total, folder, uid, "\${UUID.randomUUID()}.$extension", contentType) {
                        trySend(MediaUploadState.Progress(it))
                    }
                } ?: throw IllegalArgumentException("Unable to read selected media.")
                trySend(MediaUploadState.Success(url))
            } catch (e: CancellationException) {
                throw e
            } catch (e: Exception) {
                trySend(MediaUploadState.Error(e.localizedMessage ?: "Media upload failed."))
            } finally {
                close()
            }
        }
        awaitClose { job.cancel() }
    }.flowOn(Dispatchers.IO)

    suspend fun uploadAudioFile(file: File, folder: String): Result<String> =
        withContext(Dispatchers.IO) {
            try {
                val uid = requireUserId()
                val url = file.inputStream().use { input ->
                    uploadBytes(input, file.length(), folder, uid,
                        "\${UUID.randomUUID()}.m4a", "audio/mp4") { }
                }
                Result.success(url)
            } catch (e: CancellationException) {
                throw e
            } catch (e: Exception) {
                Result.failure(e)
            }
        }

    private fun uploadBytes(
        input: InputStream, totalBytes: Long, folder: String, uid: String,
        filename: String, contentType: String, onProgress: (Float) -> Unit
    ): String {
        val boundary = "----SocialBari\${UUID.randomUUID().toString().replace("-", "")}"
        val connection = (URL("https://api.cloudinary.com/v1_1/$cloudName/auto/upload")
            .openConnection() as HttpURLConnection).apply {
            requestMethod = "POST"
            connectTimeout = 20000
            readTimeout = 90000
            doOutput = true
            useCaches = false
            setRequestProperty("Content-Type", "multipart/form-data; boundary=$boundary")
            setChunkedStreamingMode(64 * 1024)
        }
        try {
            DataOutputStream(connection.outputStream).use { out ->
                fun field(name: String, value: String) {
                    out.writeBytes("--$boundary\r\n")
                    out.writeBytes("Content-Disposition: form-data; name=\"$name\"\r\n\r\n")
                    out.write(value.toByteArray(Charsets.UTF_8))
                    out.writeBytes("\r\n")
                }
                field("upload_preset", uploadPreset)
                field("folder", "social-bari/\${folder.trim('/')}/$uid")
                out.writeBytes("--$boundary\r\n")
                out.writeBytes("Content-Disposition: form-data; name=\"file\"; filename=\"$filename\"\r\n")
                out.writeBytes("Content-Type: $contentType\r\n\r\n")
                val buffer = ByteArray(64 * 1024)
                var sent = 0L
                while (true) {
                    val count = input.read(buffer)
                    if (count < 0) break
                    out.write(buffer, 0, count)
                    sent += count
                    if (totalBytes > 0L) onProgress((sent.toFloat() / totalBytes).coerceIn(0.02f, 0.98f))
                }
                out.writeBytes("\r\n--$boundary--\r\n")
                out.flush()
            }
            val code = connection.responseCode
            val stream = if (code in 200..299) connection.inputStream else connection.errorStream
            val response = stream?.bufferedReader(Charsets.UTF_8)?.use { it.readText() }.orEmpty()
            if (code !in 200..299) {
                val message = try { JSONObject(response).optJSONObject("error")?.optString("message").orEmpty().ifBlank { response } }
                    catch (_: Exception) { response }
                throw IllegalStateException("Cloudinary upload failed ($code): \${message.take(300)}")
            }
            val secureUrl = JSONObject(response).optString("secure_url")
            if (secureUrl.isBlank() || !secureUrl.startsWith("https://"))
                throw IllegalStateException("Cloudinary did not return a valid secure URL.")
            onProgress(1f)
            return secureUrl
        } finally {
            connection.disconnect()
        }
    }

    private fun compressImageUri(uri: Uri): ByteArray? {
        val resolver = context.contentResolver
        val bounds = BitmapFactory.Options().apply { inJustDecodeBounds = true }
        resolver.openInputStream(uri)?.use { BitmapFactory.decodeStream(it, null, bounds) }
        if (bounds.outWidth <= 0 || bounds.outHeight <= 0) return null
        var sample = 1
        while (bounds.outWidth / sample > 1280 || bounds.outHeight / sample > 1280) sample *= 2
        val options = BitmapFactory.Options().apply { inSampleSize = sample }
        val bitmap = resolver.openInputStream(uri)?.use { BitmapFactory.decodeStream(it, null, options) } ?: return null
        return try {
            val out = ByteArrayOutputStream()
            bitmap.compress(android.graphics.Bitmap.CompressFormat.JPEG, 82, out)
            out.toByteArray()
        } finally { bitmap.recycle() }
    }
}
'''
target.write_text(source)
print(f"Installed Cloudinary upload repository: {target}")
