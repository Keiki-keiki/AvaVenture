using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;
using UnityEngine.SceneManagement;

public class MainCharacter : MonoBehaviour
{
    public Rigidbody rb;
    public LayerMask groundLayer;
    public float groundCheckDistance = 0.3f;
    private bool isGrounded;

    public GameObject ene;

     public GameObject clearTextUI;
    public string nextSceneName = "CopiedScene";
    public GameObject objectE;

    public AudioClip sound1;
    AudioSource audioSource;


    void Start()
    {
        clearTextUI.SetActive(false);
        if (objectE != null)
        {
            objectE.SetActive(false);
        }
        audioSource = GetComponent<AudioSource>();
    }

    void Update()
    {
        CheckGrounded();

        if (isGrounded && Input.GetKeyDown(KeyCode.W))
        {
            rb.AddForce(0f, 200f, 0f);
        }
        if (Input.GetKey(KeyCode.D))
        {
            transform.Translate(0.0175f, 0f, -0.03f);
        }
        if (Input.GetKey(KeyCode.A))
        {
            transform.Translate(-0.0175f, 0f, 0.03f);
        }
    }

    private void OnCollisionEnter(Collision collision)
    {
        // ぶつかった相手が「Enemy」タグだったら、相手を消す
        if (collision.gameObject.CompareTag("Enemy"))
        {
            Destroy(ene);
            objectE.SetActive(true);
            audioSource.PlayOneShot(sound1);
        }
        // 
        if (collision.gameObject.CompareTag("Player"))
        {
            transform.position = new Vector3(0f, 0.6f, 3f);
        }
    }

     private void OnTriggerEnter(Collider other)
    {
        if (other.CompareTag("Goal"))  // ゴールに触れたとき
        {
            if (clearTextUI != null)
                clearTextUI.SetActive(true); // UIを表示

            Invoke(nameof(LoadNextScene), 2f); // 2秒後に切り替え
        }
    }

    void LoadNextScene()
    {
        SceneManager.LoadScene("Level2");
    }

    void CheckGrounded()
    {
        float rayStartOffset = -0.2f;  // 足元より少し上
        float checkDistance = 0.5f;   // 地面に接する程度の距離
        
        Vector3 origin = transform.position + Vector3.down * rayStartOffset;

        //Debug.DrawRay(origin, Vector3.down * checkDistance, Color.red);
        isGrounded = Physics.Raycast(origin, Vector3.down, checkDistance, groundLayer);

        //Debug.Log("isGrounded: " + isGrounded);
    }
}
