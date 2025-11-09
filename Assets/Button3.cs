using System.Collections;
using System.Collections.Generic;
using UnityEngine;

public class Button3 : MonoBehaviour
{
    public bool isPressed = false;
    private bool hasActivated = false;
    public GameObject objectA;
    public GameObject objectB;
    public GameObject objectC;
    public GameObject objectD;
    public GameObject objectE;
    public GameObject objectF;  // ← ここ追加
    public AudioClip sound5;
    AudioSource audioSource;

    void Start()
    {
        if (objectA != null && objectB != null && objectC != null && objectD != null && objectE != null && objectF != null)
        {
            Renderer renda = objectA.GetComponent<Renderer>();
            if (renda != null) renda.enabled = false;
            Renderer rendb = objectB.GetComponent<Renderer>();
            if (rendb != null) rendb.enabled = false;
            Renderer rendc = objectC.GetComponent<Renderer>();
            if (rendc != null) rendc.enabled = false;
            Renderer rendd = objectD.GetComponent<Renderer>();
            if (rendd != null) rendd.enabled = false;
            objectE.SetActive(false);

            // objectFの初期状態も必要なら設定（例：表示/非表示）
            Renderer rendf = objectF.GetComponent<Renderer>();
            if (rendf != null) rendf.enabled = true;
        }
        audioSource = GetComponent<AudioSource>();
    }

    private void OnCollisionEnter(Collision collision)
    {
        if (hasActivated) return;

        if (collision.gameObject.CompareTag("Player"))
        {
            isPressed = true;
            transform.position += new Vector3(0f, 0f, -0.1f);

            if (objectA != null && objectB != null && objectC != null && objectD != null && objectE != null && objectF != null)
            {
                Renderer renda = objectA.GetComponent<Renderer>();
                if (renda != null) renda.enabled = true;
                Renderer rendb = objectB.GetComponent<Renderer>();
                if (rendb != null) rendb.enabled = true;
                Renderer rendc = objectC.GetComponent<Renderer>();
                if (rendc != null) rendc.enabled = true;
                Renderer rendd = objectD.GetComponent<Renderer>();
                if (rendd != null) rendd.enabled = true;
                Renderer rende = objectE.GetComponent<Renderer>();
                if (rende != null) rende.enabled = true;
                objectE.SetActive(true);

                // objectFをフェードアウトしながら消去
                 audioSource.PlayOneShot(sound5);
                StartCoroutine(FadeOutAndDestroy(objectF, 2f));
            }

            hasActivated = true;
        }
    }

    private IEnumerator FadeOutAndDestroy(GameObject obj, float duration)
{
    // 子オブジェクトを含めて全部の Renderer を取得
    Renderer[] renderers = obj.GetComponentsInChildren<Renderer>();

    // 各 Renderer のマテリアルを透明モードに
    foreach (Renderer rend in renderers)
    {
        foreach (Material mat in rend.materials)
        {
            SetMaterialTransparent(mat);
        }
    }

    // 開始色を記録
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

        // すべてのマテリアルを更新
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


// マテリアルを透明モードに切り替えるヘルパー関数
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
