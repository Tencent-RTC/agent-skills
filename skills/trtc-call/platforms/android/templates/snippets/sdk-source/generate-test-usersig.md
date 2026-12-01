---
source_repo: Tencent-RTC/TUIKit_Android
baseline_commit: f8cba855b7ec5f5c535006f68b0b42feb996cb62
source_file: application/debug/src/main/java/com/tencent/qcloud/tuikit/debug/GenerateTestUserSig.kt
source_anchor: "fun genTestUserSig("
sdk_version: atomicx-core 5.3.2.0 / tuicore 8.8.7357
verified_at: 2026-11-23
verified: compiled inside tuicallkit-kt on f8cba855 (Kotlin DSL + Kotlin project and Groovy DSL + Java project, debug + release). Login success on a real device (API 29) and an emulator (API 36) was observed with the same code placed in the host app module, not in tuicallkit-kt; the tuicallkit-kt placement was only built, not run on a device
---

**这是一个整文件 snippet**：导入 `tuicallkit-kt` 之后，把下面代码块的**全部内容原样**写成新文件
`call/tuicallkit-kt/src/main/java/com/tencent/qcloud/tuikit/tuicallkit/debug/GenerateTestUserSig.kt`（目录不存在就新建）。
文件已存在则跳过，不覆盖。**AI 不得改写、不得「顺手优化」这份代码。**

与上游文件的差异只有这三处（`diff` 核对过，没有别的改动）：

1. 包名由 `com.tencent.qcloud.tuikit.debug` 改为 `com.tencent.qcloud.tuikit.tuicallkit.debug`，让 Kotlin 与 Java 宿主都能用 `import com.tencent.qcloud.tuikit.tuicallkit.debug.GenerateTestUserSig`；
2. `genTestUserSig` 由 `(userId)` 改为 `(userId, sdkAppId, secretKey)`；
3. 删除类里写死的 `SDKAPPID`、`SECRETKEY`、`TENCENT_EFFECT_LICENSE_URL`、`TENCENT_EFFECT_LICENSE_KEY` 四个常量。保留它们会在源码里留出一个让人填密钥的位置，与「SecretKey 只放 `local.properties`」冲突。

为什么放进 `tuicallkit-kt` 而不是宿主：纯 Java 宿主的 app 模块通常没有 Kotlin 插件，宿主里的 `.kt` 文件不会被编译；`tuicallkit-kt` 本身是 Kotlin 模块。

```kotlin
package com.tencent.qcloud.tuikit.tuicallkit.debug

import android.util.Base64
import org.json.JSONObject
import java.nio.charset.StandardCharsets
import java.util.zip.Deflater
import javax.crypto.Mac
import javax.crypto.spec.SecretKeySpec

/*
 *
 *
 * Description: Generates UserSig for testing. UserSig is a security signature designed
 *           by Tencent Cloud for its cloud services.
 *           It is calculated based on `SDKAppID`, `UserID`,
 *           and `EXPIRETIME` using the HMAC-SHA256 encryption algorithm.
 *
 * Attention: For the following reasons, do not use the code below in your commercial application.
 *
 *            The code may be able to calculate UserSig correctly, b
 *            ut it is only for quick testing of the SDK’s basic features,
 *            not for commercial applications.
 *            `SECRETKEY` in client code can be easily decompiled and reversed, especially on web.
 *            Once your key is disclosed, attackers will be able to steal your Tencent Cloud traffic.
 *
 *            The correct method is to deploy the `UserSig` calculation code and encryption key on your server
 *            so that your application can request a `UserSig` from your server,
 *            which will calculate it whenever one is needed.
 *            Given that it is more difficult to hack a server than a client application,
 *            server-end calculation can better protect your key.
 *
 * Reference: https://cloud.tencent.com/document/product/269/32688#Server
 */
object GenerateTestUserSig {

    /**
     * Signature validity period, which should not be set too short
     * <p>
     * Unit: Second
     * Default value: 604800 (seven days)
     */
    private const val EXPIRETIME: Long = 604_800

    /**
     * Calculating UserSig
     * <p>
     * The asymmetric encryption algorithm HMAC-SHA256 is used in the
     * function to calculate UserSig based on `SDKAppID`, `UserID`, and `EXPIRETIME`.
     *
     * @note: For the following reasons, do not use the code below in your commercial application.
     * <p>
     * The code may be able to calculate UserSig correctly,
     * but it is only for quick testing of the SDK’s basic features,
     * not for commercial applications.
     * SECRETKEY in client code can be easily decompiled and reversed, especially on web.
     * Once your key is disclosed, attackers will be able to steal your Tencent Cloud traffic.
     * <p>
     * The correct method is to deploy the `UserSig` calculation code and encryption key on your server
     * so that your application can request a `UserSig` from your server,
     * which will calculate it whenever one is needed.
     * Given that it is more difficult to hack a server than a client application,
     * server-end calculation can better protect your key.
     * <p>
     * Documentation: https://cloud.tencent.com/document/product/269/32688#Server
     */
    @JvmStatic
    fun genTestUserSig(userId: String, sdkAppId: Int, secretKey: String): String =
        genTLSSignature(sdkAppId.toLong(), userId, EXPIRETIME, null, secretKey)

    /**
     * Generating a TLS Ticket
     *
     * @param sdkappid      `appid` of your application
     * @param userId        User ID
     * @param expire        Validity period in seconds
     * @param userbuf       `null` by default
     * @param priKeyContent Private key required for generating a TLS ticket
     * @return If an error occurs, an empty string will be returned or exceptions printed.
     * If the operation succeeds, a valid ticket will be returned.
     */
    private fun genTLSSignature(
        sdkappid: Long,
        userId: String,
        expire: Long,
        userbuf: ByteArray?,
        priKeyContent: String,
    ): String {
        if (priKeyContent.isEmpty()) return ""

        val currTime = System.currentTimeMillis() / 1000
        val sigDoc = JSONObject().apply {
            put("TLS.ver", "2.0")
            put("TLS.identifier", userId)
            put("TLS.sdkappid", sdkappid)
            put("TLS.expire", expire)
            put("TLS.time", currTime)
        }
        val base64UserBuf = userbuf?.let {
            Base64.encodeToString(it, Base64.NO_WRAP).also { encoded ->
                sigDoc.put("TLS.userbuf", encoded)
            }
        }
        val sig = hmacsha256(sdkappid, userId, currTime, expire, priKeyContent, base64UserBuf)
        if (sig.isEmpty()) return ""
        sigDoc.put("TLS.sig", sig)

        val compressor = Deflater()
        compressor.setInput(sigDoc.toString().toByteArray(StandardCharsets.UTF_8))
        compressor.finish()
        val compressedBytes = ByteArray(2048)
        val compressedBytesLength = compressor.deflate(compressedBytes)
        compressor.end()
        return String(
            base64EncodeUrl(compressedBytes.copyOfRange(0, compressedBytesLength)),
            StandardCharsets.UTF_8,
        )
    }

    private fun hmacsha256(
        sdkappid: Long,
        userId: String,
        currTime: Long,
        expire: Long,
        priKeyContent: String,
        base64Userbuf: String?,
    ): String {
        val contentToBeSigned = buildString {
            append("TLS.identifier:$userId\n")
            append("TLS.sdkappid:$sdkappid\n")
            append("TLS.time:$currTime\n")
            append("TLS.expire:$expire\n")
            if (base64Userbuf != null) append("TLS.userbuf:$base64Userbuf\n")
        }
        return try {
            val byteKey = priKeyContent.toByteArray(StandardCharsets.UTF_8)
            val hmac = Mac.getInstance("HmacSHA256")
            hmac.init(SecretKeySpec(byteKey, "HmacSHA256"))
            val byteSig = hmac.doFinal(contentToBeSigned.toByteArray(StandardCharsets.UTF_8))
            Base64.encodeToString(byteSig, Base64.NO_WRAP)
        } catch (e: Exception) {
            e.printStackTrace()
            ""
        }
    }

    private fun base64EncodeUrl(input: ByteArray): ByteArray {
        val base64 = Base64.encodeToString(input, Base64.NO_WRAP).toByteArray()
        for (i in base64.indices) {
            when (base64[i].toInt().toChar()) {
                '+' -> base64[i] = '*'.code.toByte()
                '/' -> base64[i] = '-'.code.toByte()
                '=' -> base64[i] = '_'.code.toByte()
            }
        }
        return base64
    }
}
```
