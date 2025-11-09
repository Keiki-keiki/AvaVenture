using System.Collections;
using System.Collections.Generic;
using UnityEngine;

public class Iwa : MonoBehaviour
{
    public Button2 buttonScript;    // ボタンのスクリプト
    private bool isFalling = false;
    private Rigidbody rb;

    public AudioClip sound3;
    AudioSource audioSource;


    void Start()
    {
        rb = GetComponent<Rigidbody>();
        rb.useGravity = false;      // 最初は落ちない
        rb.isKinematic = true;      // 動かない状態
        audioSource = GetComponent<AudioSource>();
    }

    void Update()
    {
        if (!isFalling && buttonScript != null && buttonScript.isPressed)
        {
            isFalling = true;

            // 重力で自然に落下させる
            rb.useGravity = true;
            rb.isKinematic = false;
        }
    }

    private void OnCollisionEnter(Collision collision)
    {
        // 敵の親に Enemy タグがあるかチェック
        Transform current = collision.transform;
        while (current != null)
        {
            if (current.CompareTag("Enemy"))
            {
                // Destroy ではなくフェードアウトで削除
                StartCoroutine(FadeOutAndDestroy(current.gameObject, 1f));
                audioSource.PlayOneShot(sound3);
                break;
            }
            current = current.parent;
        }
    }

    // フェードアウトして破壊する処理（1秒）
    private IEnumerator FadeOutAndDestroy(GameObject obj, float duration)
    {
        Renderer[] renderers = obj.GetComponentsInChildren<Renderer>();
        // 各Rendererのマテリアルを透明化モードに設定
        foreach (Renderer rend in renderers)
        {
            foreach (Material mat in rend.materials)
            {
                SetMaterialTransparent(mat);
            }
        }

        // 開始時の色を記録
        Dictionary<Material, Color> originalColors = new Dictionary<Material, Color>();
        foreach (Renderer rend in renderers)
        {
            foreach (Material mat in rend.materials)
            {
                originalColors[mat] = mat.color;
            }
        }

        float elapsed = 0f;
        while (elapsed < duration)
        {
            elapsed += Time.deltaTime;
            float alpha = Mathf.Lerp(1f, 0f, elapsed / duration);

            foreach (Renderer rend in renderers)
            {
                foreach (Material mat in rend.materials)
                {
                    Color c = originalColors[mat];
                    mat.color = new Color(c.r, c.g, c.b, alpha);
                }
            }

            yield return null;
        }

        Destroy(obj);
    }

    // マテリアルを透明モードにする関数（Standard Shader用）
    private void SetMaterialTransparent(Material material)
    {
        material.SetFloat("_Mode", 3); // Transparentモード
        material.SetInt("_SrcBlend", (int)UnityEngine.Rendering.BlendMode.SrcAlpha);
        material.SetInt("_DstBlend", (int)UnityEngine.Rendering.BlendMode.OneMinusSrcAlpha);
        material.SetInt("_ZWrite", 0);
        material.DisableKeyword("_ALPHATEST_ON");
        material.EnableKeyword("_ALPHABLEND_ON");
        material.DisableKeyword("_ALPHAPREMULTIPLY_ON");
        material.renderQueue = 3000;
    }
}
