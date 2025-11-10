using System.Collections;
using System.Collections.Generic;
using UnityEngine;

public class Button2 : MonoBehaviour
{
    public bool isPressed = false;

    private void OnCollisionEnter(Collision collision)
    {
        // プレイヤーの頭で押した場合に限る
        if (collision.gameObject.tag == "Player")
        {
            // プレイヤーのY方向のベクトルが上向き（=上昇中）なら反応
            isPressed = true;
            Debug.Log("Button pressed from below!");
            transform.position += new Vector3(0f,0.1f,0f);
        }
    }
}