using System.Collections;
using System.Collections.Generic;
using UnityEngine;

public class Dousen : MonoBehaviour
{
    public GameObject B;   // InspectorでBを指定
    public GameObject C;   // InspectorでCを指定
    public GameObject D;   // InspectorでDを指定
    public GameObject E;

    public AudioClip sound4;
    AudioSource audioSource;

    void Start()
    {
        // 最初はCを非表示
        if (C != null)
        {
            C.SetActive(false);
        }
        audioSource = GetComponent<AudioSource>();
    }

    void OnCollisionEnter(Collision collision)
    {
        GameObject other = collision.gameObject;

        // Bに触れた場合はCを表示
        if (other == B)
        {
            if (C != null)
            {
                C.SetActive(true);
            }
        }

        // Enemyタグを持つものに触れた場合、Bをフェードアウトして消す
        if (collision.gameObject.CompareTag("Enemy"))
        {
            if (B != null)
            {
                audioSource.PlayOneShot(sound4);
                StartCoroutine(FadeOutAndDestroy(B, 2f));
            }

            if (C != null)
            {
                C.SetActive(true);
            }
        }
    }

    // フェードアウトして破壊する処理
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
