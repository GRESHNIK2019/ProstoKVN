package online.prostokvn.android;

import android.content.Context;
import android.content.SharedPreferences;
import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;
import android.util.Base64;
import org.json.JSONObject;
import java.nio.charset.StandardCharsets;
import java.security.KeyStore;
import java.security.SecureRandom;
import javax.crypto.Cipher;
import javax.crypto.KeyGenerator;
import javax.crypto.SecretKey;
import javax.crypto.spec.GCMParameterSpec;

/** Android Keystore-backed AES-GCM protects node credentials at rest. */
public final class SecureData {
    private static final String ALIAS = "prostokvn_android_profile_key_v1";
    private final SharedPreferences preferences;
    public SecureData(Context context) {
        preferences=context.getApplicationContext().getSharedPreferences("secure_profiles",Context.MODE_PRIVATE);
    }
    private SecretKey key() throws Exception {
        KeyStore store=KeyStore.getInstance("AndroidKeyStore");store.load(null);
        if(store.containsAlias(ALIAS))
            return ((KeyStore.SecretKeyEntry)store.getEntry(ALIAS,null)).getSecretKey();
        KeyGenerator gen=KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES,"AndroidKeyStore");
        gen.init(new KeyGenParameterSpec.Builder(ALIAS,
            KeyProperties.PURPOSE_ENCRYPT|KeyProperties.PURPOSE_DECRYPT)
            .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
            .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
            .setKeySize(256).build());
        return gen.generateKey();
    }
    public synchronized JSONObject load(){
        String encoded=preferences.getString("data","");
        if(encoded.isEmpty())return new JSONObject();
        try {
            byte[] bytes=Base64.decode(encoded,Base64.NO_WRAP);
            if(bytes.length<29||bytes.length>2_800_000)return new JSONObject();
            byte[] iv=new byte[12];System.arraycopy(bytes,0,iv,0,12);
            Cipher cipher=Cipher.getInstance("AES/GCM/NoPadding");
            cipher.init(Cipher.DECRYPT_MODE,key(),new GCMParameterSpec(128,iv));
            byte[] plain=cipher.doFinal(bytes,12,bytes.length-12);
            return new JSONObject(new String(plain,StandardCharsets.UTF_8));
        }catch(Exception exception){return new JSONObject();}
    }
    public synchronized void save(JSONObject data) throws Exception {
        byte[] plain=data.toString().getBytes(StandardCharsets.UTF_8);
        if(plain.length>2_500_000)throw new IllegalArgumentException("Data too large");
        Cipher cipher=Cipher.getInstance("AES/GCM/NoPadding");
        cipher.init(Cipher.ENCRYPT_MODE,key());
        byte[] iv=cipher.getIV();byte[] encrypted=cipher.doFinal(plain);
        byte[] packed=new byte[iv.length+encrypted.length];
        System.arraycopy(iv,0,packed,0,iv.length);
        System.arraycopy(encrypted,0,packed,iv.length,encrypted.length);
        if(!preferences.edit().putString("data",Base64.encodeToString(packed,Base64.NO_WRAP)).commit())
            throw new IllegalStateException("Saving encrypted profiles failed");
    }
}
