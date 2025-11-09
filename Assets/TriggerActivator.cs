using UnityEngine;

public class TriggerActivator : MonoBehaviour
{
    public GameObject planeToActivate; // Plane2 をここにドラッグ
    private bool hasActivated = false;
    public GameObject enemyToDrop;
    public GameObject enemyToDrop2;

    public AudioClip sound2;
    AudioSource audioSource;

    void Start()
    {
        if (planeToActivate != null)
        {
            planeToActivate.SetActive(false);
        }
        else
        {
            Debug.LogError("Plane2 (planeToActivate) がアサインされていません！");
        }
        if (enemyToDrop != null && enemyToDrop2 != null)
        {
            Rigidbody rb = enemyToDrop.GetComponent<Rigidbody>();
            Rigidbody rb2 = enemyToDrop2.GetComponent<Rigidbody>();
            if (rb != null && rb2 != null)
                rb.isKinematic = true; // 最初は落ちないように
            rb2.isKinematic = true;
        }
        audioSource = GetComponent<AudioSource>();
    }

    private void OnCollisionEnter(Collision collision)
    {
        if (!hasActivated && collision.gameObject.CompareTag("Player"))
        {
            planeToActivate.SetActive(true);
            hasActivated = true;
            transform.position = new Vector3(0f, -0.05f, 0f);
            if (enemyToDrop != null && enemyToDrop2 != null)
                    {
                        Rigidbody rb = enemyToDrop.GetComponent<Rigidbody>();
                        Rigidbody rb2 = enemyToDrop2.GetComponent<Rigidbody>();
                if (rb != null && rb2 != null)
                {
                    rb.isKinematic = false; // ここで落下開始！
                    rb2.isKinematic = false;
                    audioSource.PlayOneShot(sound2);
                    //Debug.Log("Enemy 落下開始！");
                }
                    }
        }
    }
}
